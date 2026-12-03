from __future__ import annotations

import json
import os
import sys
import time
import urllib.error
import urllib.request
from dataclasses import dataclass
from typing import Any, Callable


class InfraiError(RuntimeError):
    def __init__(self, code: str, detail: Any, status: int):
        super().__init__(f"{code}: {detail}")
        self.code = code
        self.status = status


class InfraiClient:
    base_url = "https://api.infrai.cc/v1"

    def __init__(self, api_key: str, transport: Callable[..., Any] | None = None):
        self.api_key = api_key
        self.transport = transport or urllib.request.urlopen

    def request(self, method: str, path: str, payload: dict[str, Any], request_id: str) -> dict[str, Any]:
        body = json.dumps(payload).encode("utf-8")
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Idempotency-Key": request_id,
        }
        for attempt in range(4):
            request = urllib.request.Request(self.base_url + path, data=body, headers=headers, method=method)
            try:
                response = self.transport(request, timeout=15)
                status = response.status
                raw = response.read()
            except urllib.error.HTTPError as error:
                status = error.code
                raw = error.read()
                response = error
            except urllib.error.URLError as error:
                raise RuntimeError(f"transport error: {error.reason}") from error
            envelope = json.loads(raw.decode("utf-8"))
            if status == 429 and attempt < 3:
                retry_after = response.headers.get("Retry-After")
                delay = float(retry_after) if retry_after else 2**attempt
                time.sleep(delay)
                continue
            if not envelope.get("ok"):
                error = envelope.get("error") or {}
                raise InfraiError(str(error.get("code", "REQUEST_REJECTED")), error, status)
            if status >= 500:
                raise RuntimeError(f"service status {status}")
            return envelope
        raise RuntimeError("request retries exhausted")

    def create_channel(self, channel: str, request_id: str) -> dict[str, Any]:
        return self.request("POST", "/realtime/channel/create", {
            "channel": channel, "type": "realtime", "vendor": "infrai"
        }, request_id)

    def publish_poll(self, channel: str, question: str, account_id: str, request_id: str) -> dict[str, Any]:
        return self.request("POST", "/realtime/publish", {
            "channel": channel, "event": "poll.question", "data": question, "account_id": account_id
        }, request_id)

    def issue_token(self, client_id: str, channel: str, request_id: str) -> dict[str, Any]:
        return self.request("POST", "/realtime/token/issue", {
            "client_id": client_id, "channels": [channel],
            "capabilities": ["subscribe"], "ttl_seconds": 900
        }, request_id)


@dataclass(frozen=True)
class PollRequest:
    tenant_id: str
    account_id: str
    attendee_id: str
    question: str


@dataclass(frozen=True)
class PollSession:
    channel: str
    client_token: Any
    state: str


def start_session(client: InfraiClient, request: PollRequest) -> PollSession:
    channel = f"tenant-{request.tenant_id}-session"
    client.create_channel(channel, f"{request.tenant_id}:channel")
    client.publish_poll(channel, request.question, request.account_id, f"{request.tenant_id}:poll")
    token = client.issue_token(request.attendee_id, channel, f"{request.tenant_id}:token")
    return PollSession(channel=channel, client_token=token["data"], state="ready")


def main() -> None:
    key = os.environ["INFRAI_API_KEY"]
    session = start_session(InfraiClient(key), PollRequest("demo", "acct_demo", "attendee_demo", "Which onboarding step needs review?"))
    print(json.dumps({"channel": session.channel, "state": session.state}, indent=2))


if __name__ == "__main__":
    main()
