# Model Adapter Runtime

The model adapter runtime is the `v0.2.0` boundary layer for local and cloud model calls.

It is designed to make model access real and testable without weakening the kernel's truth and approval discipline.

## Providers

| Provider | Behavior | Approval |
|---|---|---|
| `dry_run` | Default. Returns a deterministic boundary response. No network call. | Not required |
| `ollama` | Calls an Ollama-compatible `/api/generate` endpoint. Defaults to `http://127.0.0.1:11434/api/generate`. | Not required for loopback endpoints; required for non-loopback endpoints |
| `openai_compatible` | Calls an OpenAI-compatible `/v1/chat/completions` endpoint. | Required before every call |

## Approval boundary

Cloud and remote model calls are treated as external side effects.

A governed model call stores an approval request with:

- provider
- model name
- endpoint
- API key environment variable name, not the key value
- prompt SHA-256 hash
- prompt length
- system prompt SHA-256 hash, when present
- `stores_prompt_text: false`

The approval request does **not** persist the full prompt text.

An approved request can only execute when the runtime receives the same provider, model, endpoint, and prompt hash. If the prompt or endpoint changes, the call is blocked with:

```text
approval_payload_mismatch
```

## CLI examples

Dry-run model boundary:

```bash
PATH="$PWD/bin:$PATH" hermes-cli \
  --demo \
  --model-prompt "Explain the selected goal in one sentence." \
  --model-provider dry_run
```

Request approval for an OpenAI-compatible model call without executing it:

```bash
PATH="$PWD/bin:$PATH" hermes-cli \
  --demo \
  --model-prompt "Summarize the selected goal." \
  --model-provider openai_compatible \
  --model-name gpt-example \
  --model-endpoint https://api.example.com/v1/chat/completions \
  --model-api-key-env EXAMPLE_API_KEY \
  --persistence-summary
```

The output includes a `model_call.request_id`. Approve that request through the approval ledger before rerunning with:

```bash
--model-approval-request-id <approved-request-id>
```

Local Ollama endpoint:

```bash
PATH="$PWD/bin:$PATH" hermes-cli \
  --demo \
  --model-prompt "Summarize the selected goal." \
  --model-provider ollama \
  --model-name llama3.1 \
  --model-endpoint http://127.0.0.1:11434/api/generate
```

## Configuration

Config file shape:

```yaml
model:
  provider: dry_run
  name: kernel-dry-run
  endpoint: ""
  api_key_env: ""
  timeout_seconds: 30
```

Environment overrides:

```text
HCK_MODEL_PROVIDER
HCK_MODEL_NAME
HCK_MODEL_ENDPOINT
HCK_MODEL_API_KEY_ENV
HCK_MODEL_TIMEOUT_SECONDS
```

## Safety rules

- Never store API key values in config or output.
- Never persist raw prompt text in approval requests.
- Never execute cloud/remote model calls without an approved matching request.
- Never treat generated text as verified fact; downstream claims still need source evidence.
