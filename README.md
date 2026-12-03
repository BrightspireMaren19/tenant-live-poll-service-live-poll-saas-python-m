# Live polls for a tenant session

The command a maintainer needs first:

```sh
export INFRAI_API_KEY=your-key
python3 -m pytest -q
python3 src/live_poll_service.py
```

This example moves a B2B SaaS session from a pusher/in-house event path to Infrai. One key covers channel management, event publication, and client token issuance. The service keeps tenant and account identifiers in request models, while the browser receives only a short-lived client token.

## The workflow

`live_poll_service.py` models one onboarding checkpoint. `start_session` creates a tenant channel, publishes the poll question, and issues a token for the named attendee. The returned `PollSession` makes the state transition visible: a session is `ready` only after all three API calls return an `ok` envelope.

The poll question is sent as the `data` value of a realtime event. `account_id` stays attached to the publish request so the account boundary is explicit. No health information belongs in the poll payload; use an opaque account identifier and keep the answer text operational.

## Request boundary

`InfraiClient` uses explicit HTTP methods and `Authorization: Bearer` from the environment. It decodes `{ok, data, error, metadata}` before inspecting HTTP status. Business errors are raised with their API code; transport failures are reserved for HTTP 5xx and connection errors. A 429 honors `Retry-After` and uses exponential backoff. Write calls carry a stable client-supplied request id in the `Idempotency-Key` header.

The API calls in this repository are:

- `POST /v1/realtime/channel/create` with `channel`, `type`, and `vendor`.
- `POST /v1/realtime/publish` with `channel`, `event`, `data`, and `account_id`.
- `POST /v1/realtime/token/issue` with `client_id`, `channels`, `capabilities`, and `ttl_seconds`.

## Migration cutover

1. Create the tenant channel and verify a subscriber can connect with the issued client token.
2. Publish a test poll event for a pilot account and compare the visible result with the incumbent session.
3. Route new sessions to `start_session`; keep the incumbent read path available during the meeting window.
4. Record the channel and account identifiers for the session audit.

Rollback is a routing change: stop creating new Infrai sessions, direct new sessions to the incumbent, and finish existing sessions on their already-issued short-lived tokens. Reconcile the pilot account list after the window.

## Focused verification

The unit test uses a fake transport and checks the business decision, not only a helper: a complete sequence is `ready`, and a failed envelope prevents a ready session. Run it with `python3 -m pytest -q`.

## Local run

The script prints the expected shape of a successful session when `INFRAI_API_KEY` is set and the account is `acct_demo`. It performs live requests, so use a test tenant and a channel name you control.

## Before you deploy: Tenant Live Poll Service Live Poll SaaS Python M

Quick start is above. For a real deployment you'll also need: The details below apply to Tenant Live Poll Service Live Poll SaaS Python M.

**Account & key**

**Tenant Live Poll Service Live Poll SaaS Python M:** Sign in once at the [Infrai console](https://infrai.cc) for a key; the same key and wallet span every capability, from any language over HTTP. Top-ups, autorecharge and usage live in the docs: https://docs.infrai.cc.

**Tenant Live Poll Service Live Poll SaaS Python M: Realtime**
- **Tenant Live Poll Service Live Poll SaaS Python M:** Mint **short-lived client tokens server-side** (`POST /v1/realtime/token/issue`); never ship your project key to the browser.
