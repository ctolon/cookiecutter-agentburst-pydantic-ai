# Using the agents from other programs

Create a key once. `act_as` lets the key name the user whose conversations these are, in `X-User-Id`:

```sh
docker compose exec -T api agentburst-admin create-key coding --scope chat --scope act_as --scope agents:read
export AGENTBURST_KEY=abk_...
```

| Program |{% if cookiecutter.mcp_server %} MCP |{% endif %} Skill (HTTP) |{% if cookiecutter.openai_api %} As a model |{% endif %}{% if cookiecutter.a2a %} A2A |{% endif %}
| --- |{% if cookiecutter.mcp_server %} --- |{% endif %} --- |{% if cookiecutter.openai_api %} --- |{% endif %}{% if cookiecutter.a2a %} --- |{% endif %}
| Claude Code |{% if cookiecutter.mcp_server %} yes |{% endif %} yes |{% if cookiecutter.openai_api %} through LiteLLM |{% endif %}{% if cookiecutter.a2a %} no client |{% endif %}
| Codex |{% if cookiecutter.mcp_server %} yes |{% endif %} yes |{% if cookiecutter.openai_api %} through LiteLLM |{% endif %}{% if cookiecutter.a2a %} no client |{% endif %}
| OpenCode |{% if cookiecutter.mcp_server %} yes |{% endif %} yes |{% if cookiecutter.openai_api %} yes |{% endif %}{% if cookiecutter.a2a %} no client |{% endif %}
| Pi |{% if cookiecutter.mcp_server %} yes |{% endif %} yes |{% if cookiecutter.openai_api %} yes |{% endif %}{% if cookiecutter.a2a %} no client |{% endif %}
#% if cookiecutter.mcp_server or cookiecutter.openai_api or cookiecutter.a2a
| LiteLLM |{% if cookiecutter.mcp_server %} yes |{% endif %}  |{% if cookiecutter.openai_api %} yes |{% endif %}{% if cookiecutter.a2a %} yes |{% endif %}
#% endif
{{ "" }}
An agent that asks a question passes it on in every way. An operation that needs approval waits until the user decides in the application.

```mermaid
flowchart LR
  coding[Claude Code, Codex,<br/>OpenCode, Pi]
  other[LiteLLM, your programs]
#% if cookiecutter.mcp_server
  coding -- MCP --> mcp["/mcp<br/>a tool for each agent"]
  other -- MCP --> mcp
#% endif
  coding -- skill ask-agent --> http["/v1/agents/…"]
#% if cookiecutter.openai_api
  coding & other -- as a model --> openai["/v1/chat/completions"]
#% endif
#% if cookiecutter.a2a
  other -- A2A --> a2a["/a2a/…"]
#% endif
  http --> runs[The same runs, agents,<br/>limits and approvals]
#% if cookiecutter.mcp_server
  mcp --> runs
#% endif
#% if cookiecutter.openai_api
  openai --> runs
#% endif
#% if cookiecutter.a2a
  a2a --> runs
#% endif
```
#% if cookiecutter.mcp_server
{{ "" }}
## MCP

`/mcp` offers every agent as the tool `ask_<slug>`. `mcp_server.approvals: true` lets the other program pass on the user's approval as well. Leave it off unless that program asks the user before each tool call: otherwise its model could approve by itself.

Clients of the protocol from 2026-07-28 on send no `initialize`, and can show a question of an agent to their user as a form. Older ones get the question as text and answer with the tool `answer_question`. The same address serves both.

**Claude Code**

```sh
claude mcp add --transport http agents http://localhost:8000/mcp --header "Authorization: Bearer $AGENTBURST_KEY" --header "X-User-Id: $USER"
```

**Codex**, in `~/.codex/config.toml`:

```toml
[mcp_servers.agents]
url = "http://localhost:8000/mcp"
bearer_token_env_var = "AGENTBURST_KEY"
env_http_headers = { "X-User-Id" = "USER" }
tool_timeout_sec = 600
```

**OpenCode**, in `opencode.json`:

```json
{
  "mcp": {
    "agents": {
      "type": "remote",
      "url": "http://localhost:8000/mcp",
      "oauth": false,
      "timeout": 600000,
      "headers": { "Authorization": "Bearer {env:AGENTBURST_KEY}", "X-User-Id": "{env:USER}" }
    }
  }
}
```

**Pi**, in its MCP configuration: the same address and headers, see [its documentation](https://github.com/earendil-works/pi/blob/main/packages/coding-agent/docs/mcp.md).
#% endif
{{ "" }}
## Skill, without MCP

`integrations/ask-agent` is a skill with a small Python script that calls the HTTP API. Copy the folder to where the program looks for skills:

```sh
cp -r integrations/ask-agent ~/.claude/skills/            # Claude Code
cp -r integrations/ask-agent ~/.agents/skills/            # Codex, OpenCode, Pi
export AGENTBURST_URL=http://localhost:8000 AGENTBURST_USER=$USER
```
#% if cookiecutter.openai_api
{{ "" }}
## As a model

`/v1/chat/completions` takes the slug of an agent as `model`. Coding programs send their own tools with every request; set `api.ignore_client_tools: true` to drop these, otherwise the request is refused. The agent then answers with **its** tools and cannot edit your files, so this is for conversations, not for coding.

**OpenCode**, in `opencode.json`:

```json
{
  "provider": {
    "agents": {
      "npm": "@ai-sdk/openai-compatible",
      "options": { "baseURL": "http://localhost:8000/v1", "apiKey": "{env:AGENTBURST_KEY}", "headers": { "X-User-Id": "{env:USER}" } },
      "models": { "assistant": {} }
    }
  }
}
```

**Pi**, in `~/.pi/agent/models.json`:

```json
{
  "providers": {
    "agents": {
      "baseUrl": "http://localhost:8000/v1",
      "api": "openai-completions",
      "apiKey": "$AGENTBURST_KEY",
      "headers": { "X-User-Id": "me" },
      "models": [{ "id": "assistant" }]
    }
  }
}
```

Claude Code speaks the Anthropic API and Codex the OpenAI Responses API; LiteLLM translates both. With LiteLLM on port 4000:

```sh
ANTHROPIC_BASE_URL=http://localhost:4000 ANTHROPIC_AUTH_TOKEN=$LITELLM_KEY claude --model assistant
codex -c model=assistant -c model_provider=litellm -c 'model_providers.litellm={name="litellm", base_url="http://localhost:4000/v1", env_key="LITELLM_KEY", wire_api="responses"}'
```

Claude Code adds its own reminders to the user's message; the agent sees these too.
#% endif
#% if cookiecutter.a2a
{{ "" }}
## A2A

Card: `/a2a/<slug>/.well-known/agent-card.json`, address: `POST /a2a/<slug>`. For other agent servers, such as LiteLLM. The card names the public address of this API, so that address must be reachable from there. The coding programs above have no A2A client.
#% endif
#% if cookiecutter.mcp_server or cookiecutter.openai_api or cookiecutter.a2a
{{ "" }}
## LiteLLM

`integrations/litellm.yaml` holds the entries for all of these. The other direction, LiteLLM as the source of models for the agents, is `provider: litellm` under `llm.models`.
#% endif
{{ "" }}