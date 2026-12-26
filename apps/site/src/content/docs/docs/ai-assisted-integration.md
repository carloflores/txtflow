---
title: AI-assisted integration
description: A copy-ready prompt that lets Claude or another coding assistant integrate TxtFlow safely.
---

## Let an assistant do the wiring

AI coding assistants are good at connecting a small, well-documented API. The
hard part is giving them the exact contract, the guardrails, and a clear finish
line. This guide provides a copy-ready prompt for Claude Code, Cursor, Copilot,
ChatGPT, or a similar assistant working inside your repository.

The prompt below tells the assistant to inspect your project first, use only the
documented TxtFlow endpoints, keep the API key on the server, handle retries with
idempotency, and add tests that never send a real SMS.

## Before you paste

1. Open your project at the repository root in the assistant.
2. Have an API key and your TxtFlow base URL ready. Do not paste them into the
   prompt; the assistant should read them from environment variables.
3. Replace the `<...>` placeholder with your actual flow.
4. If you already know where the integration belongs, name that file or module.

You can use the prompt as-is for a first implementation, then use the review
prompt at the end to audit the result.

## Integration prompt

Copy this block with the **Copy** button in its corner, then replace the `<...>`
placeholder with your actual flow:

```text
You are integrating TxtFlow into this repository. TxtFlow is an SMS API backed
by the user's own paired Android phone. Work inside the existing codebase and
follow its conventions.

GOAL
Add a small, production-ready server-side TxtFlow integration for:
<describe the flow, for example: send an order-ready SMS when an order is marked
ready, and store the returned message ID on the order>.

If the framework or the right module is obvious, proceed. If this repository has
no server-side runtime, stop and explain what is missing instead of exposing the
API key in client code.

STEP 1 — INSPECT FIRST
- Identify the language, framework, package manager, test runner, and how
  environment variables are validated.
- Find the server-side module where outbound notifications belong.
- Look for existing HTTP clients, logging, error handling, and queue patterns to
  reuse.
- Do not restructure unrelated code.

TXTFLOW CONTRACT — do not invent endpoints or fields
- Base URL: process.env.TXTFLOW_BASE_URL
- API key: process.env.TXTFLOW_API_KEY. Server-side only.
- Send: POST {TXTFLOW_BASE_URL}/v1/messages
  Headers:
    Authorization: Bearer <API key>
    Content-Type: application/json
    Idempotency-Key: <stable value, maximum 64 characters>
  Body:
    {
      "to": "+E164 number",
      "body": "message text",
      "deviceId": null,
      "metadata": { "yourKey": "yourValue" }
    }
  Success: 201 Created. If the idempotency key was already used, 200 OK with the
  existing message.
- Read: GET {TXTFLOW_BASE_URL}/v1/messages/{messageId}
  Headers:
    Authorization: Bearer <API key>
- Message statuses: queued, fetched, sent, delivered, failed.
  sent means Android handed the SMS to the radio, not that the recipient received
  it. delivered requires a carrier delivery report, which is not guaranteed.
- Error envelope:
  { "error": { "code": "unauthorized", "message": "..." } }
- Common errors: 400 invalid request, 401 invalid key, 403 missing scope,
  404 unknown message, 409 state conflict, 422 validation failure, 429 rate limit
  with Retry-After, 5xx server error.
- Default rate limit: 60 requests per minute per API key.
- Not available: webhooks, message listing, scheduled sends, contacts, groups,
  and templates. Poll GET /v1/messages/{id} for status.
- Messages leave the user's paired Android phone. The gateway must be online.

IMPLEMENT
1. A typed, server-side client module with sendMessage(input) and
   getMessage(messageId).
2. Environment validation and .env.example entries for TXTFLOW_BASE_URL and
   TXTFLOW_API_KEY. Never include real values.
3. Idempotency derived by the caller from the logical event, such as
   order-1042-ready. It must stay the same across retries. Do not use a random
   value for each attempt.
4. A request timeout of 15 seconds. Retry 429 and 5xx with exponential backoff.
   Do not retry 400, 401, 403, or 404 without changing the request. Never retry
   without the same idempotency key.
5. Wire the client into the flow described in GOAL and persist the returned
   message ID where it is useful for support and status checks.
6. Redact API keys, OTPs, message bodies, and personal data from logs.
7. Tests using a mocked fetch or HTTP client. Tests must never send a real SMS.
   Cover success, 401, 429, timeout, and an idempotent replay.
8. Do not add a dependency unless the project already has a suitable HTTP client.
9. Keep the change focused. Do not invent a webhook handler, message inbox, or
   scheduling system.

SECURITY
- Never put the API key in browser code, a mobile app bundle, or a public config.
- Validate E.164 numbers before calling TxtFlow.
- Do not send marketing without consent and opt-out handling.
- Treat message content as personal data.

WHEN DONE
- List every file changed.
- List the environment variables to set.
- Explain how to run the tests and how to try one real send manually.
- State assumptions and anything you could not verify.
- Run the repository's lint, typecheck, and test commands if they exist.
```

## What good output looks like

A good integration usually contains:

- One server-only module with `sendMessage` and `getMessage` functions.
- A typed request and response shape, not `any`.
- Environment validation with clear startup errors.
- A stable idempotency key per logical event.
- Timeouts, backoff, and a clear retry policy.
- A mocked test suite that passes without a live TxtFlow instance.
- No new framework or dependency unless the project already uses one.
- A small diff that follows the existing folder and naming conventions.

## Review the result

Check these before accepting the change:

- [ ] The API key is read from the server environment only.
- [ ] The browser never imports the TxtFlow client module.
- [ ] The client calls `POST /v1/messages` and `GET /v1/messages/{id}` only.
- [ ] The idempotency key is stable across retries.
- [ ] Requests have a timeout.
- [ ] `429` and `5xx` retry with backoff; other errors do not loop.
- [ ] Logs contain no keys, OTPs, or full message bodies.
- [ ] Tests mock the network and never send a real SMS.
- [ ] The code treats `sent` as pending, not delivered.
- [ ] The returned message ID is stored or surfaced somewhere useful.

## Common assistant mistakes

Watch for these failure modes:

- **Calling TxtFlow from the browser.** The key would be exposed. Move the call
  to your server.
- **Inventing endpoints.** There are no webhook, list-messages, contacts, or
  schedule endpoints today. The assistant may confidently make them up.
- **Generating a new idempotency key per retry.** That defeats idempotency and
  can create duplicate SMS.
- **Treating `sent` as delivered.** `sent` only means Android handed the message
  to the radio.
- **Polling in a tight loop.** Use backoff and a bounded number of attempts.
- **Logging the full request.** API keys and OTPs end up in logs.
- **Adding a new HTTP library for one call.** Reuse the project's client if it
  has one.

## Follow-up review prompt

After the assistant implements the integration, paste this to audit it:

```text
Review the TxtFlow integration you just added against the contract below. Do not
add new features. Report concrete problems and fix only the ones that are clear.

Contract:
- POST /v1/messages with Authorization: Bearer TXTFLOW_API_KEY and a stable
  Idempotency-Key of at most 64 characters.
- GET /v1/messages/{id} for status.
- Statuses: queued, fetched, sent, delivered, failed. sent is not delivered.
- No webhooks, message listing, schedules, contacts, groups, or templates exist.
- 60 requests/minute/key by default; 429 includes Retry-After.
- 400, 401, 403, and 404 are not retryable without a fix. 429 and 5xx are, with
  backoff and the same idempotency key.

Check:
1. Is the API key server-side only?
2. Is the idempotency key stable and persisted correctly?
3. Are timeouts, retries, and error handling safe?
4. Are secrets and message contents absent from logs?
5. Do tests mock the network and cover failure paths?
6. Is the diff minimal and consistent with this repository?

Report each finding with file and line, then make the smallest safe fixes.
```

## Test one real send

After the assistant is done:

1. Set `TXTFLOW_BASE_URL` and `TXTFLOW_API_KEY` in your local environment.
2. Use your own phone number as the recipient.
3. Trigger the flow once and confirm a `201` and a message ID.
4. Watch the dashboard until the status reaches `sent` or `delivered`.
5. Repeat the same idempotency key and confirm no second message is created.
6. Open the app while the gateway is offline and confirm the message waits in
   the queue.

## Next steps

- [Build with TxtFlow](/docs/build-with-txtflow/) — a manual integration
  walkthrough with code.
- [Public API](/docs/api/) — the complete endpoint reference.
- [Integration Recipes](/docs/integration-recipes/) — OTP, reminders, alerts, and
  delivery tracking patterns.
- [Security](/docs/security/) — how keys, tokens, and tenant isolation work.
