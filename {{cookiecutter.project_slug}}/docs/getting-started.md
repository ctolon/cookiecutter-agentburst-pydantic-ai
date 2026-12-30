#% set p = cookiecutter
# The first hour

From an empty folder to an agent of your own. Nothing here needs Docker or an account.

```mermaid
flowchart LR
  run[1 Start] --> look[2 Look inside] --> agent[3 An agent] --> tool[4 A tool]{% if p.rag %} --> know[5 Knowledge]{% endif %} --> model[{{ 6 if p.rag else 5 }} A real model]
```

## 1. Start

```sh
make dev data=data/dev
```

The API and a worker run in one process with a PostgreSQL of their own. `data/dev` keeps everything for the next start; without `data` it is deleted at the end. The start prints an administrator key and what it found: agents, tools, features.

```sh
export ADMIN_KEY=abk_...        # the key that was printed
curl localhost:8000/v1/agents/assistant/invoke -H "X-API-Key: $ADMIN_KEY" -H "X-User-Id: ada" \
  -H "Content-Type: application/json" -d '{"input": "hello world to Ada"}'
```

`X-User-Id` says which user is talking. An administrator may speak for anybody; in production your application or an access token does.

## 2. Look inside

#% if p.playground
Open http://localhost:8000/playground and sign in with the key. Ask `Send ada@example.com the message "Hi"`. You see the tool call, the question whether it may run, and the answer. `make chat` shows the same in the terminal.
#% else
Ask for `Send ada@example.com the message \"Hi\"` in the same way. The status is `interrupted`: the message waits for the user's approval.
#% endif
{{ "" }}
#% if p.llm_provider == "fake"
The model behind it is **scripted**. It answers by keyword, so that everything can be tried and tested without an account.
#% endif
{{ "" }}
What you just used:

```mermaid
sequenceDiagram
  participant Y as You
  participant A as API
  participant H as Harness
  participant M as Model
  Y->>A: invoke
  A->>H: run
  H->>M: instructions, tools, question
  M-->>H: call send_message(to, text)
  H-->>Y: interrupted: may this run?
  Y->>A: resume: approve
  A->>H: go on from the checkpoint
  H->>H: send once, through the action ledger
  H->>M: result
  M-->>Y: answer
```

## 3. An agent

Agents are data, so this needs no code and no restart:

```sh
curl localhost:8000/v1/agents -H "X-API-Key: $ADMIN_KEY" -H "Content-Type: application/json" -d '{
  "slug": "greeter", "name": "Greeter",
  "config": {"system_prompt": "You greet people. Be brief.", "tools": ["hello_world"]}
}'
```

Now `/v1/agents/greeter/invoke` works. All fields: [agents.md](agents.md).

## 4. A tool

Copy `src/agentburst/agent_runtime/tools/own/greeting.py` to a new file beside it, rename the function and change what it returns. Start again, or use `make dev reload=1 data=data/dev`. The new tool is in the list that the start prints; add its name to `tools` of an agent. More: [how-to/add-a-tool.md](how-to/add-a-tool.md).

#% if p.rag
## 5. Knowledge

Upload a file and let the agent search it: [add-a-knowledge-base.md](how-to/add-a-knowledge-base.md) has the commands. Development uses the embedding `hash`, which matches words, so ask with words that are in the file.

#% endif
## {{ 6 if p.rag else 5 }}. A real model

#% if p.llm_provider == "fake"
Three lines in `app.env`:

```sh
LLM__MODELS__DEFAULT__PROVIDER=openai
LLM__MODELS__DEFAULT__MODEL=your-model
LLM__MODELS__DEFAULT__API_KEY=your-key
```

They win over `llm` in `deploy/config.yaml`; once it works, write the model down there and keep only the key in `app.env`. Providers and their names: [adapters.md](adapters.md#models).
#% elif p.llm_provider in ["ollama", "vllm"]
`deploy/config.yaml` already names {{ p.llm_provider }}, its address and `{{ p.llm_model }}`. It needs no key. Other providers: [adapters.md](adapters.md#models).
#% elif p.llm_provider == "bedrock"
`deploy/config.yaml` already names Bedrock, the region and `{{ p.llm_model }}`. The AWS credentials go into `app.env`. Other providers: [adapters.md](adapters.md#models).
#% else
`deploy/config.yaml` already names {{ p.llm_provider }} and `{{ p.llm_model }}`. A key goes into `app.env` as `LLM_API_KEY`; while it is missing, a scripted model answers. Other providers: [adapters.md](adapters.md#models).
#% endif
{{ "" }}
## Where to go from here

| You want to | Read |
|---|---|
| Understand what happens around the model | [harness.md](harness.md) |
| Let the agent remember | [memory.md](memory.md) |
| Have several of something | [how-to/have-several.md](how-to/have-several.md) |
| Build something bigger | [how-to/build-a-custom-harness.md](how-to/build-a-custom-harness.md) |
| Put it on a server | [operations.md](operations.md){% if p.kubernetes %}, [kubernetes.md](kubernetes.md){% endif %} |
