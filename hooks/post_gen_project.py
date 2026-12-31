"""Removes what was not chosen, names the package, and writes the lock file."""

import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path.cwd()
SLUG, PACKAGE = "{{ cookiecutter.project_slug }}", "{{ cookiecutter.package_name }}"
NAME, DESCRIPTION = {{ cookiecutter.project_name|tojson }}, {{ cookiecutter.description|tojson }}
RAG, ALL = {{ cookiecutter.rag }}, {{ cookiecutter.all_adapters }}
SANDBOX = "{{ cookiecutter.sandbox }}"
SRC, INTEGRATION = "src/agentburst", "tests/integration"


def remove(keep: bool, *paths: str) -> None:
    if keep:
        return
    for path in paths:
        target = ROOT / path
        if target.is_dir():
            shutil.rmtree(target)
        else:
            target.unlink()


def choose(chosen: str, folder: str, names: list[str], part: bool = True) -> None:
    for name in names:
        remove(part and (ALL or name == chosen), f"{SRC}/adapters/{folder}/{name}.py")


choose("{{ cookiecutter.queue }}", "queue", ["nats", "kafka", "rabbitmq", "temporal", "sqs", "pubsub", "service_bus"])
choose("{{ cookiecutter.event_bus }}", "eventbus", ["nats", "postgres", "rabbitmq", "kafka"])
remove(ALL or "{{ cookiecutter.event_bus }}" in ("rabbitmq", "kafka"), f"{SRC}/adapters/eventbus/tail.py")
choose("{{ cookiecutter.audit_copy }}", "audit", ["s3", "postgres", "kafka"])
remove(ALL or "{{ cookiecutter.queue }}" == "temporal", "tests/contract/test_temporal.py", "tests/contract/test_workflows.py", "docs/temporal.md",
       f"{SRC}/adapters/queue/contents.py", f"{SRC}/agent_runtime/workflows.py", f"{SRC}/agent_runtime/durable.py")
remove(ALL or "{{ cookiecutter.audit_copy }}" != "none", f"{SRC}/adapters/audit", "tests/contract/test_audit_copy.py")
if RAG:
    stores = ["milvus", "pgvector", "qdrant", "elasticsearch", "opensearch", "weaviate", "chroma", "redis", "mongodb", "pinecone"]
    choose("{{ cookiecutter.vector_store }}", "vector", stores)
    choose("{{ 's3' if cookiecutter.file_storage == 'ceph' else cookiecutter.file_storage }}", "storage", ["s3", "azure_blob", "gcs"])
remove(ALL or "{{ cookiecutter.queue }}" == "service_bus", "deploy/servicebus.json")
remove(RAG, f"{SRC}/adapters/vector", f"{SRC}/adapters/storage", f"{SRC}/adapters/embedding", f"{SRC}/application/knowledge.py", f"{SRC}/application/passages.py", f"{SRC}/application/sources.py", f"{SRC}/adapters/documents", f"{SRC}/adapters/persistence/passages.py", "tests/unit/test_reader.py", f"{INTEGRATION}/test_sources.py",
       f"{SRC}/api/routers/knowledge.py", "tests/contract/test_vectors.py", "tests/contract/test_storage.py", f"{INTEGRATION}/test_knowledge.py",
       f"{INTEGRATION}/test_search.py", f"{SRC}/adapters/persistence/filters.py")  # fmt: skip
remove(RAG, f"{SRC}/application/artifacts.py", f"{INTEGRATION}/test_artifacts.py")
remove(ALL or {{ cookiecutter.mongodb_keys }}, f"{SRC}/adapters/keys/mongodb.py")
remove({{ cookiecutter.jwt_auth }}, *(f"{SRC}/adapters/auth/{x}.py" for x in ("jwt", "oauth2", "claims")))
remove({{ cookiecutter.openai_api }}, f"{SRC}/api/routers/openai.py", f"{SRC}/api/routers/responses.py", f"{INTEGRATION}/test_openai.py")
remove({{ cookiecutter.ag_ui }}, f"{SRC}/api/routers/agui.py", f"{INTEGRATION}/test_agui.py")
remove({{ cookiecutter.a2a }}, f"{SRC}/api/routers/a2a.py", f"{SRC}/agent_runtime/tools/a2a.py", f"{INTEGRATION}/test_a2a.py")
remove({{ cookiecutter.mcp }}, f"{SRC}/agent_runtime/tools/mcp.py", f"{INTEGRATION}/test_mcp.py", f"{INTEGRATION}/test_mcp_writes.py", f"{SRC}/adapters/mcp", f"{SRC}/api/routers/mcp.py")
remove({{ cookiecutter.playground }}, f"{SRC}/playground", f"{SRC}/chat.py", f"{INTEGRATION}/test_playground.py", f"{INTEGRATION}/test_chat.py")
WEB_SEARCH = "{{ cookiecutter.web_search }}"
remove({{ cookiecutter.mcp_server }}, f"{SRC}/api/routers/mcp_server.py", f"{INTEGRATION}/test_mcp_server.py")
remove({{ cookiecutter.mcp_server or cookiecutter.openai_api or cookiecutter.a2a }}, "integrations/litellm.yaml")
remove(WEB_SEARCH != "none", f"{SRC}/adapters/web.py", "tests/unit/test_web.py")
remove(WEB_SEARCH == "searxng", "deploy/searxng.yml")
remove({{ cookiecutter.schedules }}, f"{SRC}/api/routers/schedules.py", f"{SRC}/application/schedules.py", f"{INTEGRATION}/test_schedules.py")
remove({{ cookiecutter.skills }}, f"{SRC}/skills", f"{SRC}/application/proposals.py", f"{SRC}/adapters/skills", f"{INTEGRATION}/test_skills.py")
remove({{ cookiecutter.evals }}, f"{SRC}/evals", f"{INTEGRATION}/test_evals.py")
ENGINE = "{{ cookiecutter.flow_engine }}"
remove(ENGINE != "langgraph", f"{SRC}/agent_runtime/flows/pydantic_graph.py", f"{INTEGRATION}/test_flow_recovery.py")
remove(ENGINE != "pydantic_graph", f"{SRC}/agent_runtime/flows/langgraph.py", *(f"{SRC}/adapters/persistence/{x}.py" for x in ("flow_checkpoints", "langgraph_folder", "langgraph_state")), f"{INTEGRATION}/test_langgraph_flows.py")
remove({{ cookiecutter.opentelemetry }}, f"{INTEGRATION}/test_otlp.py")
remove({{ cookiecutter.vault or cookiecutter.aws_secrets or cookiecutter.azure_secrets or cookiecutter.gcp_secrets }}, "tests/contract/test_secrets.py")
remove("{{ cookiecutter.code_interpreter }}" in ("javascript", "both"), f"{SRC}/agent_runtime/javascript.py")
remove({{ cookiecutter.mlflow }}, "src/agentburst/adapters/mlflow_prompts.py", "tests/integration/test_mlflow.py")
remove(SANDBOX != "none", f"{SRC}/agent_runtime/sandbox")
for provider in ("docker", "pod", "opensandbox", "openshell", "kubernetes", "microvm", "microsandbox", "e2b", "daytona", "modal"):
    if SANDBOX not in ("none", "all", provider):
        remove(False, f"{SRC}/agent_runtime/sandbox/{provider}.py")
LOCAL = ("docker", "pod", "opensandbox", "openshell", "kubernetes", "microvm", "microsandbox")
remove(SANDBOX != "none", "tests/unit/test_sandbox_output.py")
remove(SANDBOX in (*LOCAL, "all"), "tests/contract/test_sandbox.py")
KUBERNETES, MONITORING = {{ cookiecutter.kubernetes }}, {{ cookiecutter.monitoring }}
remove(SANDBOX in ("kubernetes", "all"), "kubernetes/sandbox")
remove(KUBERNETES and SANDBOX in ("pod", "all"), "kubernetes/sandbox-pods")
remove(KUBERNETES, "kubernetes/workers")
if not KUBERNETES and SANDBOX in ("kubernetes", "all"):  # the pool also serves an application in Compose
    remove(False, "kubernetes/sandbox/kustomization.yaml", "kubernetes/sandbox/app.yaml", "kubernetes/sandbox/access.yaml")
remove(KUBERNETES, "kubernetes/base", "kubernetes/dev", "kubernetes/production", "kubernetes/argocd", "docs/kubernetes.md", "deploy/kustomization.yaml", ".github/workflows/release.yml")
remove(KUBERNETES and MONITORING, "kubernetes/monitoring")
if MONITORING:
    remove(KUBERNETES, "deploy/grafana/kustomization.yaml")
if KUBERNETES:
    remove(RAG, "kubernetes/workers/documents")
    remove({{ cookiecutter.web }}, "kubernetes/base/web.yaml", "kubernetes/production/web.env")
    remove(RAG and "{{ cookiecutter.file_storage }}" == "filesystem", "kubernetes/base/files.yaml")
    remove(WEB_SEARCH == "searxng", "kubernetes/base/searxng.yaml")
    remove(RAG and {{ cookiecutter.ocr }}, "kubernetes/base/docling.yaml")
if not any((ROOT / "kubernetes").iterdir()):
    remove(False, "kubernetes")
remove(SANDBOX in ("opensandbox", "all"), "deploy/opensandbox.toml")
remove(SANDBOX in ("openshell", "all"), "deploy/openshell.toml")
remove(SANDBOX != "none", "docs/sandbox.md")
remove({{ cookiecutter.playground }}, "docs/playground-and-chat.md")
remove({{ cookiecutter.rag }}, "tests/unit/test_vector_settings.py", "docs/vector-stores.md", "docs/knowledge.md")
remove(RAG, "docs/how-to/encrypt-passages.md", "docs/how-to/add-a-knowledge-base.md", "docs/how-to/add-a-document-source.md")
remove(SANDBOX != "none", "docs/how-to/add-a-sandbox.md")
remove({{ cookiecutter.a2a }}, "docs/how-to/add-a-remote-agent.md")
remove({{ cookiecutter.schedules }}, "docs/how-to/add-a-schedule.md")
remove({{ cookiecutter.evals }}, "docs/how-to/add-an-evaluation.md")
if {{ cookiecutter.evals }}:
    remove(RAG, f"{SRC}/evals/search.py")
remove({{ cookiecutter.skills }}, "docs/how-to/add-a-skill.md")
remove({{ cookiecutter.mcp }}, "docs/how-to/add-an-mcp-server.md", "docs/how-to/add-a-browser.md", "docs/how-to/connect-accounts-of-users.md", f"{SRC}/domain/forms.py", "tests/unit/test_forms.py")
remove({{ cookiecutter.web }}, "web")
if {{ cookiecutter.web }}:
    remove(RAG, "web/src/app/admin/(panel)/knowledge", "web/src/components/admin/knowledge.tsx")
remove({{ cookiecutter.web and cookiecutter.proxy }}, "deploy/Caddyfile")
remove({{ cookiecutter.monitoring }}, "deploy/prometheus", "deploy/alertmanager", "deploy/grafana")
remove({{ cookiecutter.code_review }}, ".opencodereview", ".github/workflows/code-review.yml")
remove({{ cookiecutter.openwiki }}, ".openwikiignore", ".github/workflows/openwiki.yml")
remove({{ cookiecutter.code_review or cookiecutter.openwiki }}, "docs/how-to/review-and-describe-the-code.md")
remove({{ cookiecutter.github_actions }}, ".github", ".gitleaks.toml", ".grype.yaml")
remove({{ cookiecutter.pre_commit }}, ".pre-commit-config.yaml")
remove("{{ cookiecutter.license }}" != "none", "LICENSE")

# --- where this project comes from, for scripts/upgrade.py ---
TEMPLATE, REPOSITORY = {{ cookiecutter._template|tojson }}, {{ cookiecutter._repo_dir|tojson }}
# A relative path counts from where cookiecutter was started, which is not here.
REPOSITORY = next((str(p) for start in (os.environ.get("PWD", ""), ROOT.parent) if (p := Path(start, REPOSITORY)).is_dir()), REPOSITORY)
ANSWERS = json.loads({{ cookiecutter|tojson|tojson }})


def _git(*args: str) -> str:
    done = subprocess.run(["git", "-C", REPOSITORY, *args], capture_output=True, text=True)
    return done.stdout.strip() if not done.returncode else ""


commit = ""
if _git("rev-parse", "--show-prefix") == "" and not _git("status", "--porcelain"):  # with changes in it, no commit says what was used
    commit = _git("rev-parse", "HEAD")
    origin = re.sub(r"^(https?://)[^/@]*@", r"\1", _git("remote", "get-url", "origin"))  # a password in it stays here
    TEMPLATE = origin or str(Path(REPOSITORY).resolve())
made = {"template": TEMPLATE, "commit": commit, "answers": {k: v for k, v in ANSWERS.items() if not k.startswith("_")}}
(ROOT / ".template.json").write_text(json.dumps(made, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")

# --- names ---
# The template uses the package name `agentburst`, so that it stays readable Python. Metric names (agentburst_...) keep it.
TEXT = {".txt", ".py", ".toml", ".yaml", ".yml", ".md", ".sh", ".example", ".env", ".json", ".tsx", ".ts", ""}
for path in ROOT.rglob("*"):
    if not path.is_file() or path.suffix not in TEXT or path.name in ("package-lock.json", ".template.json"):
        continue
    text = new = path.read_text(encoding="utf-8")
    if "web" not in path.relative_to(ROOT).parts[:1]:
        new = re.sub(r"\bagentburst-(?=[a-z])", f"{SLUG}-", new)
        new = re.sub(r"\bagentburst\b(?![-_])", PACKAGE, new) if path.suffix != ".json" else new
    # What the user wrote comes last, so that it stays as it is.
    new = new.replace('"__DESCRIPTION__"', json.dumps(DESCRIPTION, ensure_ascii=False)).replace("__DESCRIPTION__", DESCRIPTION)
    new = new.replace("__PROJECT_NAME__", NAME)
    if new != text:
        path.write_text(new, encoding="utf-8")
if PACKAGE != "agentburst":
    (ROOT / "src/agentburst").rename(ROOT / "src" / PACKAGE)

(ROOT / "deploy/init.sh").chmod(0o755)

if NAME.isascii() and shutil.which("uv"):  # the name in large letters, for the banner at the start; edit it as you like
    art = subprocess.run(["uvx", "pyfiglet", "-f", "small", "-w", "120", NAME], capture_output=True, text=True)
    if not art.returncode and art.stdout.strip():
        lines = [line.rstrip() for line in art.stdout.splitlines()]
        (ROOT / "src" / PACKAGE / "banner.txt").write_text("\n".join(x for x in lines if x) + "\n", encoding="utf-8")

# --- the tables in docs/configuration.md, from the settings of this project ---
done = subprocess.run([sys.executable, "docs/tables.py"], cwd=ROOT, capture_output=True, text=True)
if done.returncode:
    print(f"docs/tables.py reported:\n{done.stderr}", file=sys.stderr)

# --- tidy up ---
if not shutil.which("uv"):
    print("uv was not found (https://docs.astral.sh/uv/). Before the first build run: uv lock", file=sys.stderr)
    sys.exit(0)
for command in (["uvx", "ruff", "check", "--no-cache", "--fix", "-q", "src", "tests"], ["uvx", "ruff", "format", "--no-cache", "-q", "src", "tests"], ["uv", "lock", "-q"]):
    if command[1] == "lock" and os.environ.get("AGENTBURST_NO_LOCK"):
        continue
    done = subprocess.run(command, cwd=ROOT, capture_output=True, text=True)
    if done.returncode:
        print(f"`{' '.join(command)}` reported:\n{done.stdout}{done.stderr}", file=sys.stderr)
print(f"\nCreated {SLUG}. Next:\n  cd {SLUG}\n  make up\nREADME.md explains the rest.")
