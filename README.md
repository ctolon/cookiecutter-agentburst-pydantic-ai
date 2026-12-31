# Agentburst template for Pydantic AI

A cookiecutter template for a general-purpose chatbot built on [Pydantic AI](https://pydantic.dev/docs/ai/) 2.85 and Pydantic AI Harness 1.1: FastAPI, a worker, a Next.js web application with an admin console, Docker Compose and Kubernetes. It comes with two example tools: `hello_world` reads, `send_message` asks for approval and writes to a mock system.

## Use

```sh
uvx cookiecutter path/to/cookiecutter-agentburst-pydantic-ai
cd agentburst && make up
```

It needs `uv` and Docker. To try it without Docker use `make dev`: everything runs in one process with a temporary PostgreSQL, and is deleted at the end.

Press Enter at every question and you get a project that runs without any account: a scripted model, NATS and Milvus. Without questions:

```sh
uvx cookiecutter --no-input path/to/cookiecutter-agentburst-pydantic-ai \
  project_name="Acme Desk" llm_provider=anthropic queue=postgres vector_store=pgvector
```

## What happens

```mermaid
flowchart LR
  you[Your answers] --> render[Cookiecutter fills in<br/>names and conditions]
  render --> hook[Hook: deletes what was not chosen,<br/>renames the package]
  hook --> tidy[Writes the settings tables,<br/>formats, locks versions]
  tidy --> project[Your project]
  project --> dev[make dev<br/>one process] & up[make up<br/>Compose]
```

The project is yours from then on. `make upgrade` in it brings in what the template has changed since, see [below](#upgrade-a-project). Two kinds of choices are easy to mix up:

```mermaid
flowchart TB
  q{When can it change?} --> t[Template option<br/>is the code there at all?]
  q --> s[Setting in deploy/config.yaml<br/>is it on, and with which values?]
  q --> a[Definition of an agent<br/>does this agent use it?]
  t -- new project --> t2[sandbox, web, kubernetes]
  s -- restart --> s2[models, limits, backends]
  a -- at once, through the API --> a2[prompt, tools, memory, knowledge]
```

## Options

The default is bold. What you do not choose leaves no code, dependency or service in the project.

| Option | Values |
|---|---|
| `python_version` | **3.14**, 3.13, 3.12 |
| `license` | **none**, MIT, Apache-2.0 |
| `llm_provider` | **fake**, openai, anthropic, azure_openai, google_genai, bedrock, ollama, vllm, litellm, openai_compatible, mistral, groq, deepseek, xai, openrouter, together, fireworks |
| `all_llm_providers` | no: installs the packages of every provider |
| `queue` | **nats**, postgres, redis, kafka, rabbitmq, temporal, sqs, pubsub, service_bus |
| `event_bus` | **redis**, nats, postgres, kafka, rabbitmq: live events between processes |
| `rag` | **yes**: document upload, search, reranker |
| `ocr` | no: a docling-serve server that reads scans, pictures and old Office formats |
| `vector_store` | **milvus**, pgvector, qdrant, elasticsearch, opensearch, weaviate, chroma, redis, mongodb, pinecone |
| `file_storage` | **filesystem** (local, NFS), s3 (AWS S3; MinIO for development), ceph, azure_blob, gcs |
| `audit_copy` | **none**, s3, postgres, kafka: a second copy of the audit trail |
| `embedding_provider` | **hash** (development), openai_compatible, azure_openai, google_genai, bedrock, ollama, cohere, voyageai |
| `all_adapters` | no: keeps every queue, vector store, storage and audit adapter, to switch by configuration |
| `vault`, `aws_secrets`, `azure_secrets`, `gcp_secrets` | no: sources of secrets besides environment variables and files, and a KMS that locks the encryption keys |
| `mongodb_keys` | no: MongoDB as a place for the locked encryption keys, besides the database |
| `jwt_auth` | **yes**: JWT, OIDC and OAuth2 besides API keys and basic auth |

Features of the harness. The choice sets up the default assistant; each assistant can be changed later:

| Option | What it does |
|---|---|
| `planning` | **yes**: a to-do list |
| `agent_files` | **scratch** (for one conversation), persistent (`/memories/` for each user), none |
| `long_term_memory` | no: an `AGENTS.md` the assistant keeps by itself |
| `subagents` | **yes**: an example subagent |
| `skills` | **yes**: folders with a `SKILL.md` |
| `code_interpreter` | **none**, python (code mode; the code may also call the read-only tools you choose), javascript (QuickJS), both |
| `sandbox` | **none**, docker, opensandbox, openshell, pod, kubernetes, microvm, microsandbox, e2b, daytona, modal, all |
| `flow_engine` | **pydantic_graph**, langgraph, both: the library for graph flows, processes whose steps code decides. With LangGraph the state after every step is kept, and an operator can correct it |
| `mcp` | **yes**: tools from MCP servers |
| `mcp_server` | **yes**: offers the assistants over MCP; Claude Code, Codex, OpenCode, Pi and LiteLLM connect, see `docs/clients.md` in the project |
| `web_search` | **none**, searxng, tavily, brave: web search and page reading |

What is not a question is in every project and set for each assistant: file permissions, structured output, answers checked against a rubric, summarization, context cleaning, tool search, fallback models, call limits, your own capabilities.

| Option | What it adds |
|---|---|
| `a2a` | no: offers the assistants over A2A and uses other A2A agents as tools |
| `openai_api`, `ag_ui` | **yes**: an OpenAI-compatible API, an AG-UI endpoint |
| `schedules` | **yes**: runs by cron expression |
| `web`, `proxy` | **yes**: Next.js application, HTTPS with Caddy |
| `monitoring` | **yes**: Prometheus, Alertmanager, Grafana |
| `opentelemetry`, `langfuse`, `mlflow` | no |
| `playground` | **yes**: a page in the API and a terminal chat that show every step of an agent |
| `kubernetes` | **yes**: plain manifests with kustomize, an Argo CD application, a migration job |
| `app_uid` | **10001**: number of the user that the containers run as |
| `evals`, `github_actions`, `pre_commit` | **yes** |
| `code_review`, `openwiki` | no: [Open Code Review](https://github.com/alibaba/open-code-review) comments on pull requests, [OpenWiki](https://github.com/langchain-ai/openwiki) keeps a wiki and `AGENTS.md`. Both need a model of their own |

In every project: approvals, an action ledger, continuing after a crash, reconnecting to the event stream, masking of personal data, encrypted storage, an audit chain, quotas, rate limits, webhooks, feedback, data export and deletion. LangSmith is off.

## Documentation

Every project brings its own documentation in `docs/`, cut to the options you chose: the first hour, architecture, the harness with diagrams, memory, knowledge bases, persistence, every adapter, configuration tables, security, operations, a system design in pictures, and a guide for everything that can be added.

## Upgrade a project

Every project has a `.template.json` with the template, its commit and your answers. In the project:

```sh
make upgrade                 # what the template has changed since
make upgrade set=mcp=true    # the same state, another answer
```

```mermaid
flowchart LR
  old[Template then] --> diff[What has changed<br/>between the two]
  new[Template now] --> diff
  diff --> merge[Three-way merge] --> branch[A branch for you to read]
  project[Your project<br/>with your code] --> merge
```

It commits the result on a new branch. Lines that both sides have changed are marked as a conflict; then it stops before the commit, and you resolve them. This needs the template to be a Git repository, and a project made from a committed state of it.

## Changing the template

- The files are in `{{cookiecutter.project_slug}}/`. Conditions are lines such as `#% if cookiecutter.x` … `#% endif`. `.ts`, `.tsx`, `.css` and `.json` files are copied as they are.
- In the source the package is always called `agentburst`; `hooks/post_gen_project.py` deletes what was not chosen and renames the rest.

- Projects out there upgrade from commit to commit. So once a migration in `migrations/versions` is released, add a new one instead of changing it.

This creates projects with fourteen sets of choices and runs the checks and tests of each:

```sh
uvx --with cookiecutter --with pytest-xdist --with pyyaml pytest tests -n 3
```

## License

The template is under the [MIT license](LICENSE). The option `license` decides about the project you make with it: `none` adds no license file, and the project is yours.
