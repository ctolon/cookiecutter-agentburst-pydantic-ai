#% set p = cookiecutter
# Configuration

## Where values come from

```mermaid
flowchart LR
  env[Environment variables<br/>A__B=...] --> wins
  dotenv[.env in the working folder] --> wins
  secrets[File in AGENTBURST_SECRETS] --> wins
  config[File in AGENTBURST_CONFIG<br/>deploy/config.yaml] --> wins
  profiles[Profiles in AGENTBURST_PROFILES] --> wins
  default[Default in settings.py] --> wins[Settings]
```

The first source that has a value wins, from top to bottom. Both files may be YAML or JSON and have the same form; keep what is secret in the second one, or name references in the first.

Profiles are ready sets of settings below your own files: [choose-a-setup.md](choose-a-setup.md#profiles).

- The setting `a.b.c` is the environment variable `A__B__C`. Lists and maps are written as JSON: `API__SERVE='["agents","conversations"]'`.
- In Compose, `deploy/config.yaml` is mounted into the containers and `app.env` holds the environment variables. The file `.env` belongs to Compose itself: services, ports, passwords.
- A name that does not exist in a section is ignored, so check a change with `agentburst-admin dry-run`.

### References to secrets

Every setting may hold a reference instead of a value. It is resolved once, at the start:

| Reference | Reads |
|---|---|
| `env:NAME` | An environment variable |
| `file:/run/secrets/name` | A file, without the line break at its end |
#% if p.vault
| `vault:path#field` | HashiCorp Vault, KV version 2, with the settings in `vault` |
#% endif
#% if p.aws_secrets
| `aws:name#field` | AWS Secrets Manager |
#% endif
#% if p.azure_secrets
| `azure:name#field` | Azure Key Vault |
#% endif
#% if p.gcp_secrets
| `gcp:name#field` | Google Secret Manager, newest version |
#% endif
{{ "" }}
{% if p.vault or p.aws_secrets or p.azure_secrets or p.gcp_secrets %}`#field` picks a field of a secret that is JSON. {% endif %}A changed secret counts after a restart, or for the sections of [live-configuration.md](live-configuration.md) with the next change.

### Common changes

| Goal | Setting |
|---|---|
| Another model | `llm.models`, `llm.default` |
| Trust a company's certificate authority | `tls.ca_file` |
| Other time limits | `llm.models.<name>.timeout`, `runs.timeout_seconds`{% if p.mcp %}, `mcp_servers.<name>.timeout`{% endif %}{% if p.sandbox != "none" %}, `sandbox.command_seconds`{% endif %} |
| Replace the rules every agent follows | `agents.ground_rules` |
| Give prompts a variable | `agents.variables`: {% raw %}`{company: Example}`, then `{{ company }}` in a prompt{% endraw %} |
| Serve only a part of the API | `api.serve`, see [operations.md](operations.md#serve-only-what-is-needed) |
| Turn approvals on or off | `hitl`, see [security.md](security.md#approval-policy) |
| Change the first agent | `agents.seed`, before `agentburst-admin seed` runs |

## All settings

The tables are written from the code by `docs/tables.py`, and a test compares them. After a change in `settings.py` run `python docs/tables.py`. `<name>` stands for a key of your choice and `[]` for an entry of a list.

<!-- settings: written by docs/tables.py -->
<!-- end of settings -->

## All fields of an agent

This is the body of `POST /v1/agents` under `config`. [agents.md](agents.md) explains the fields by topic.

<!-- agent: written by docs/tables.py -->
<!-- end of agent -->
