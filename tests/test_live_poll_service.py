import pytest

from src.live_poll_service import InfraiError, InfraiClient, PollRequest, start_session


class FakeResponse:
    def __init__(self, envelope, status=200):
        self.status = status
        self.headers = {}
        self._body = envelope

    def read(self):
        import json
        return json.dumps(self._body).encode("utf-8")


def test_complete_onboarding_checkpoint_is_ready():
    responses = iter([
        FakeResponse({"ok": True, "data": {}}),
        FakeResponse({"ok": True, "data": {}}),
        FakeResponse({"ok": True, "data": {"token": "client-token"}}),
    ])
    client = InfraiClient("test-key", lambda request, timeout: next(responses))

    session = start_session(client, PollRequest("t1", "acct1", "user1", "Ready?"))

    assert session.state == "ready"
    assert session.channel == "tenant-t1-session"


def test_rejected_channel_does_not_create_ready_session():
    client = InfraiClient("test-key", lambda request, timeout: FakeResponse({
        "ok": False, "data": None, "error": {"code": "rejected", "message": "channel"}, "metadata": {}
    }, 400))

    with pytest.raises(InfraiError):
        start_session(client, PollRequest("t1", "acct1", "user1", "Ready?"))
