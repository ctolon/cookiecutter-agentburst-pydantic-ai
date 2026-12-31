#% set p = cookiecutter
# __PROJECT_NAME__

__DESCRIPTION__

The agent layer is [Pydantic AI](https://pydantic.dev/docs/ai/) with [Pydantic AI Harness](https://pydantic.dev/docs/ai/harness/), the API is FastAPI{% if p.web %}, the web application Next.js with Tailwind CSS{% endif %}, and everything runs in Docker Compose{% if p.kubernetes %} or Kubernetes{% endif %}.

## Quick start

```sh
make up                 # creates the secrets, builds and starts everything, creates the default assistant
make admin-key n=alex   # your own administrator key; shown once
```

Without Docker: `make dev`. The API and the worker run in one process with a temporary PostgreSQL; the queue, vectors and files stay in memory, and everything is deleted at the end. `make dev data=data/dev` keeps it, and `sqlite=1` takes SQLite instead of PostgreSQL.{% if p.web %} For the web application run `make web` in a second terminal.{% endif %}

#% if p.web
- Chat: http://localhost:3100 (demo login: any user name)
- Admin console: http://localhost:3100/admin
#% endif
- API documentation: http://localhost:8000/docs
#% if p.playground
- Playground, with `make dev`: http://localhost:8000/playground. In the terminal: `make chat`
#% endif
#% if p.monitoring
- Grafana: http://localhost:3001 (`admin`, the password is in `.env`)
#% endif
{{ "" }}
#% if p.llm_provider == "fake"
It starts with a **scripted model** that answers by keyword and needs no account. Try `hello world to Ada` or `Send ada@example.com the message "Hi"`. For a real model, change `llm` in `deploy/config.yaml` and put its key into `app.env` as `LLM_API_KEY`.
#% elif p.llm_provider in ["ollama", "vllm"]
Model: {{ p.llm_provider }}, `{{ p.llm_model }}`. Its address is in `deploy/config.yaml`.
#% elif p.llm_provider == "bedrock"
Model: Bedrock, `{{ p.llm_model }}`. Put the AWS credentials into `app.env`; the region is in `deploy/config.yaml`.
#% else
**Do this first:** run `make init` and put the model's key into `app.env` as `LLM_API_KEY`. Model: {{ p.llm_provider }}, `{{ p.llm_model }}` (`deploy/config.yaml`).
#% endif
{{ "" }}
With the API:

```sh
KEY=$(docker compose exec -T api agentburst-admin create-key app --scope chat --scope act_as)
curl localhost:8000/v1/agents/assistant/invoke -H "X-API-Key: $KEY" -H "X-User-Id: ada" \
  -H "Content-Type: application/json" -d '{"input": "Send a message to ada@example.com: \"Hi\""}'
```

The status is `interrupted`, and `approvals` holds the action that waits for the user. `RUN` is the `id` of that answer. Their decision, with `approvals[0].id` in place of the dots:

```sh
curl localhost:8000/v1/runs/$RUN/resume -H "X-API-Key: $KEY" -H "X-User-Id: ada" \
  -H "Content-Type: application/json" -d '{"decisions": [{"approval_id": "...", "type": "approve"}], "mode": "wait"}'
```

## Where to change what

| What | Where |
|---|---|
| Your own tools (`greeting.py` and `messages.py` are examples) | `src/agentburst/agent_runtime/tools/own/`, [guide](docs/how-to/add-a-tool.md) |
| What the model always knows, what it must not say | `context/own/` and `guards/own/` in `src/agentburst/agent_runtime`, [guide](docs/how-to/add-a-context-source.md), [guide](docs/how-to/add-a-guard.md) |
| The assistant: prompt, subagents, files, memory, limits | {% if p.web %}The admin console or {% endif %}`/v1/agents`, [docs/agents.md](docs/agents.md) |
| Settings and feature switches | `deploy/config.yaml`; all of them: [docs/configuration.md](docs/configuration.md) |
| Settings and secrets from JSON files | `AGENTBURST_CONFIG=/path/config.json`, `AGENTBURST_SECRETS=/path/secrets.json`; the same form, the second one is optional. Environment variables win over secrets, secrets over the configuration |
| Environment variables that override them, and keys | `app.env` (the setting `a.b` is `A__B`) |
| Which services run, ports{% if p.web %}, web login{% endif %} | `.env` |
#% if p.web
| What users read about each tool | `web/src/lib/tools.ts` |
#% endif
{{ "" }}
The package of an adapter loads when it is first used. Packages of adapters you do not use may be missing; when one is needed, the error names the `uv sync --extra …` command. For a smaller image see `EXTRAS` in `.env`.

## Documentation

New here: [the first hour](docs/getting-started.md). Everything else: [docs/README.md](docs/README.md).

| To | Read |
|---|---|
| Understand it | [System design](docs/system-design.md), [architecture](docs/architecture.md), [the harness](docs/harness.md), [memory](docs/memory.md){% if p.rag %}, [knowledge](docs/knowledge.md){% endif %}, [persistence](docs/persistence.md) |
| Set it up | [Choose a setup](docs/choose-a-setup.md), [configuration](docs/configuration.md), [adapters](docs/adapters.md), [security](docs/security.md), [live configuration](docs/live-configuration.md){% if p.sandbox != "none" %}, [sandbox](docs/sandbox.md){% endif %} |
| Run it | [Reference architecture](docs/reference-architecture.md), [hardening](docs/production-hardening.md), [operations](docs/operations.md){% if p.kubernetes %}, [Kubernetes](docs/kubernetes.md){% endif %}{% if p.playground %}, [playground and terminal chat](docs/playground-and-chat.md){% endif %} |
| Extend it | [Add a tool](docs/how-to/add-a-tool.md), [have several](docs/how-to/have-several.md) of something, [build a custom harness](docs/how-to/build-a-custom-harness.md) and the [other guides](docs/README.md#how-to) |

## Architecture

```
{% if p.web %}browser → web (session) → {% endif %}api, worker → application (use cases, ports) → domain
adapters and agent_runtime implement the ports; bootstrap.py puts everything together
```

`domain` and `application` import no framework, and only `agent_runtime` uses the harness. `make check` enforces it.

## Production architecture

```mermaid
flowchart LR
  gw[Gateway<br/>TLS, sign-in] --> api[api]
#% if p.web
  gw --> web[web] --> api
#% endif
  api & worker[workers] --> pg[(PostgreSQL)] & redis[(Redis)] & models[Models, tools]
  worker --- nats[[NATS]]
#% if p.rag
  api & worker --> vec[(Vector store)] & s3[(Object storage)]
#% endif
```

| Component | Its job |
|---|---|
| `api` | Requests, event streams and short answers. Keeps nothing itself, so any number may run |
| `worker` | Answers in the background, documents, webhooks, recovery and everything that repeats |
#% if p.web
| `web` | The web application and the session of the browser |
#% endif
| PostgreSQL | Everything that must not be lost: conversations, checkpoints, memory, approvals, audit log |
| NATS JetStream | The queue between `api` and `worker`. Carries ids only |
| Redis | Pieces of an answer while it is written, and rate limits |
#% if p.rag
| Vector store | Passages of documents, found by meaning |
| Object storage | Uploaded files and artifacts |
#% endif
{{ "" }}
All of them in one drawing, with ports, numbers, settings and what happens when one fails: [docs/reference-architecture.md](docs/reference-architecture.md). NATS, Redis and the stores can be exchanged by configuration: [docs/adapters.md](docs/adapters.md).

## How it behaves

- **Runs.** `invoke` and `stream` run in the API process, `runs` goes through the queue to a worker{% if p.queue == "temporal" or p.all_adapters %}; with Temporal in `steps` all three do{% endif %}. When a process dies, another worker continues from the checkpoint. A client that lost its connection continues with `GET /v1/runs/{id}/events` and `Last-Event-ID`.
- **Approval.** Every tool that changes something asks the user first. An approval works once, expires, and is tied to the arguments.
- **Action ledger.** A call that changes something is written down first and carries an idempotency key. A call whose answer was lost is not repeated, and neither is another one with the same target; its result is looked up. If that fails too, `agentburst-admin actions` lists it and `agentburst-admin settle` closes it.
- **Personal data.** E-mail addresses, phone numbers, IBANs, card numbers and Turkish identity numbers reach an external model as `<EMAIL_1>` and so on. Detection works by pattern; names and places need [Presidio](docs/how-to/mask-names.md). Conversations, approvals, notes and checkpoints are encrypted in the database{% if p.rag %}, uploaded files before they are stored; passages are **not**, unless you [switch it on](docs/how-to/encrypt-passages.md), and vectors never are{% endif %}.
- **Images and speech.** Off by default: `features.images`, `features.speech`, [guide](docs/how-to/add-images-and-speech.md).
- **From other programs.** Claude Code, Codex, OpenCode, Pi and LiteLLM: [docs/clients.md](docs/clients.md).
- **Protection.** `guardrails` checks messages, tool results and answers, also while they are streamed, and removes keys from them. `quota.tokens_per_day` limits each user.
#% if p.openai_api
- **OpenAI-compatible API.** `POST /v1/responses`, which can also ask for approval, and `POST /v1/chat/completions`; `model` is the assistant's short name. Tools that need approval are only offered with `X-Thread-Id`.
#% endif
#% if p.ag_ui
- **AG-UI.** `POST /v1/agents/{name}/agui`, for clients such as CopilotKit.
#% endif
#% if p.a2a
- **A2A.** The card is at `/a2a/{name}/.well-known/agent-card.json`, the endpoint is `POST /a2a/{name}`. Set `a2a.public_url` when others reach it from outside.
#% endif
#% if p.schedules
- **Schedules.** `POST /v1/schedules` asks a question regularly, by cron expression.
#% endif
#% if p.queue == "temporal" or p.all_adapters
- **Temporal.** Every job is a workflow: follow it at http://localhost:8233. Only ids and names of tools reach Temporal, never the text of a conversation. `queue.temporal_mode: steps` makes every step of an answer visible: [docs/temporal.md](docs/temporal.md).
#% endif
{{ "" }}
## Before production

`ENVIRONMENT=production` refuses to start with unsafe settings (scripted model, missing encryption key, actions without approval{% if p.rag %}, `hash` embeddings{% endif %}). The rest is up to you:

1. Delete the example tools and `adapters/demo`.
2. End TLS at {% if p.web and p.proxy %}the `proxy` service or {% endif %}your own proxy; the services only listen on `127.0.0.1`.
3. Back up the database and, somewhere else, the encryption key: [guide](docs/how-to/back-up-and-restore.md). Without the key, conversations cannot be opened. Read the [threat model](docs/threat-model.md), and name tools that read the web in `hitl.untrusted`.
4. The single-node services in Compose have no passwords and are meant for development; use your own clusters.
#% if p.web
5. Switch the web login to OIDC: `WEB_AUTH_MODE=oidc`, `OIDC_*` and `WEB_SITE_URL` in `.env`; the callback is `<WEB_SITE_URL>/api/oidc/callback`. Limit `/admin` and `/api/staff*` to your internal network.
#% endif
#% if p.sandbox in ["docker", "all"]
{{ 6 if p.web else 5 }}. The Docker sandbox reaches the host's Docker socket, which equals root on the host: [docs/sandbox.md](docs/sandbox.md).
#% endif
{{ "" }}
#% if p.kubernetes
## Kubernetes

Plain manifests with kustomize, for Argo CD or `kubectl`: [docs/kubernetes.md](docs/kubernetes.md). The migration of every version runs before its pods.

#% endif
## Development

```sh
make check      # lint, types, layer rules
make test       # unit and integration tests; starts PostgreSQL and Redis containers itself
make contract   # every adapter against its real service
make e2e        # against the running stack
#% if p.evals
make eval       # after changing the model: ready-made questions, src/agentburst/evals/cases.yaml
#% endif
#% if p.web
make openapi    # after changing the API: writes the web client's types
#% endif
```

#% if p.web
Web: `cd web && npm ci && npm test && npm run build`; browser tests with `E2E_STAFF_KEY=abk_… npm run e2e`.
#% endif
{{ "" }}