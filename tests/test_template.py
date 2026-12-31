"""Creates projects with different choices and runs each project's own checks.

    uvx --with cookiecutter --with pytest-xdist --with pyyaml pytest tests -n 3

Needs uv and Docker. Set TEST_POSTGRES_URL and TEST_REDIS_URL to share running servers between the projects.
"""

import json
import os
import re
import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from cookiecutter.main import cookiecutter

TEMPLATE = Path(__file__).parent.parent
OPTIONS = json.loads((TEMPLATE / "cookiecutter.json").read_text())
SWITCHES = [k for k, v in OPTIONS.items() if isinstance(v, bool)]
OFF = dict.fromkeys(SWITCHES, False)
ON = dict.fromkeys(SWITCHES, True)

PROJECTS = {
    "defaults": {},
    "minimal": {**OFF, "kubernetes": True, "queue": "postgres", "event_bus": "postgres", "agent_files": "none"},
    "openshell": {**OFF, "flow_engine": "langgraph", "web_search": "tavily", "mcp_server": True, "queue": "postgres", "sandbox": "openshell"},
    "microsandbox": {**OFF, "sandbox": "microsandbox", "queue": "redis", "event_bus": "nats", "code_interpreter": "python", "playground": True},
    "modal": {**OFF, "sandbox": "modal", "queue": "postgres"},
    "everything": {**ON, "flow_engine": "both", "web_search": "searxng", "sandbox": "all", "code_interpreter": "both", "agent_files": "persistent", "license": "MIT"},
    "renamed": {"project_name": "Ada's Desk", "project_slug": "ada-desk", "package_name": "desk", "description": 'A "quoted" one',
                "flow_engine": "langgraph", "queue": "kafka", "event_bus": "kafka", "audit_copy": "postgres", "vector_store": "chroma", "file_storage": "azure_blob", "embedding_provider": "ollama",
                "llm_provider": "anthropic", "sandbox": "docker", "code_interpreter": "python", "a2a": True, "license": "Apache-2.0"},
    "aws": {"python_version": "3.12", "queue": "sqs", "vector_store": "opensearch", "file_storage": "s3", "embedding_provider": "bedrock",
            "llm_provider": "bedrock", "aws_secrets": True, "sandbox": "e2b", "mcp": False, "schedules": False, "opentelemetry": True},
    "azure": {"python_version": "3.13", "queue": "service_bus", "vector_store": "redis", "azure_secrets": True, "embedding_provider": "azure_openai", "llm_provider": "azure_openai",
              "sandbox": "daytona", "openai_api": False, "vault": True, "code_interpreter": "javascript", "evals": False},
    "google": {"queue": "pubsub", "vector_store": "pinecone", "file_storage": "gcs", "ocr": True, "gcp_secrets": True, "embedding_provider": "google_genai", "llm_provider": "google_genai",
               "sandbox": "pod", "ag_ui": False, "skills": False, "langfuse": True, "mlflow": True, "code_review": True, "openwiki": True, "jwt_auth": False},
    "no_knowledge": {"rag": False, "skills": False, "audit_copy": "s3", "queue": "rabbitmq", "event_bus": "rabbitmq", "llm_provider": "ollama", "subagents": False, "planning": False,
                     "agent_files": "persistent", "long_term_memory": True, "proxy": False, "monitoring": False},
    "temporal": {"flow_engine": "both", "audit_copy": "kafka", "sandbox": "kubernetes", "queue": "temporal", "vector_store": "mongodb", "file_storage": "ceph", "embedding_provider": "cohere", "llm_provider": "openrouter"},
    "own_models": {"sandbox": "microvm", "queue": "redis", "vector_store": "weaviate", "embedding_provider": "openai_compatible", "llm_provider": "vllm", "all_llm_providers": True, "web": False},
    "qdrant": {"sandbox": "opensandbox", "vector_store": "qdrant", "embedding_provider": "voyageai", "llm_provider": "openai", "all_adapters": True, "a2a": True, "mcp": False},
}  # fmt: skip


def run(where: Path, *command: str, **env: str) -> str:
    keep = {k: v for k, v in os.environ.items() if k != "VIRTUAL_ENV"}
    done = subprocess.run(command, cwd=where, capture_output=True, text=True, env={**keep, **env})
    assert done.returncode == 0, f"{' '.join(command)}\n{done.stdout[-6000:]}\n{done.stderr[-3000:]}"
    return done.stdout


@pytest.fixture(scope="module", params=PROJECTS)
def project(request: pytest.FixtureRequest, tmp_path_factory: pytest.TempPathFactory) -> Path:
    out = tmp_path_factory.mktemp(request.param)
    return Path(cookiecutter(str(TEMPLATE), no_input=True, output_dir=str(out), extra_context=PROJECTS[request.param]))


def test_nothing_of_the_template_is_left(project: Path) -> None:
    for path in project.rglob("*"):
        # These two say where the project comes from.
        if path.is_file() and path.name not in ("uv.lock", ".template.json", "upgrade.py") and path.suffix not in (".ico", ".png", ".woff2"):
            text = path.read_text(encoding="utf-8")
            assert not re.search(r"cookiecutter|__PROJECT_NAME__|__DESCRIPTION__|#% ", text), path


def test_everything_is_english(project: Path) -> None:
    for path in project.rglob("*"):
        if path.is_file() and path.suffix in (".py", ".md", ".ts", ".tsx", ".yaml", ".yml", ".json", ".sh", ".toml", ".css"):
            assert not re.search("[\u011f\u0131\u015f\u011e\u0130\u015e]", path.read_text(encoding="utf-8")), path


def test_links_in_the_documentation_exist(project: Path) -> None:
    for page in [project / "README.md", *project.glob("docs/**/*.md")]:
        for link in re.findall(r"\]\((?!http)([^)#]+)\)", page.read_text()):
            assert (page.parent / link).exists(), f"{page.name}: {link}"


def test_deployment_files_are_valid(project: Path) -> None:
    run(project, "deploy/init.sh")
    env = (project / ".env.example").read_text()
    every = re.search(r"Known here:\n#\s+(.*)", env)[1].replace("none", "").split()  # type: ignore[index]
    run(project, "docker", "compose", "config", "-q")
    services = run(project, "docker", "compose", "config", "--services", COMPOSE_PROFILES=",".join(every)).split()
    chosen = re.search(r"^COMPOSE_PROFILES=(.*)$", env, re.M)[1]  # type: ignore[index]
    assert {"api", "worker", "migrate", "postgres", "redis"} <= set(services)
    assert set(filter(None, chosen.split(","))) <= set(every)
    split = run(project, "docker", "compose", "-f", "docker-compose.yml", "-f", "docker-compose.workers.yml", "config", "--services").split()
    assert {"worker", "worker-webhooks", "worker-scheduler"} <= set(split)
    for path in [*project.glob(".github/workflows/*.yml"), *project.glob(".pre-commit-config.yaml")]:
        yaml.safe_load(path.read_text())
    if (project / "deploy/prometheus").exists():
        run(project, "make", "alerts")


def test_manifests_are_valid(project: Path) -> None:
    folder = project / "kubernetes"
    if not (folder / "base").exists():
        pytest.skip("no Kubernetes")
    for path in [*folder.rglob("*.yaml"), *project.glob("deploy/**/kustomization.yaml")]:
        list(yaml.safe_load_all(path.read_text()))
    for env in ("dev", "production"):
        text = run(project, "kubectl", "kustomize", f"kubernetes/{env}")
        objects = {(x["kind"], x["metadata"]["name"]): x for x in yaml.safe_load_all(text)}
        assert {("Job", "migrate"), ("Deployment", "api"), ("Deployment", "worker")} <= set(objects)
        assert (("Deployment", "web") in objects) == (project / "web").exists()
        check = subprocess.run(
            ["docker", "run", "--rm", "-i", "ghcr.io/yannh/kubeconform:v0.8.0", "-strict", "-ignore-missing-schemas"],
            input=text, capture_output=True, text=True,
        )  # fmt: skip
        assert check.returncode == 0, check.stdout
    overlay = folder / "split"
    overlay.mkdir()
    (overlay / "kustomization.yaml").write_text("resources: [../base]\ncomponents: [../workers]\n")
    names = {x["metadata"]["name"] for x in yaml.safe_load_all(run(project, "kubectl", "kustomize", "kubernetes/split")) if x["kind"] == "Deployment"}
    shutil.rmtree(overlay)
    assert "worker" not in names and {"worker-runs", "worker-webhooks", "worker-scheduler"} <= names


def test_the_code_is_clean(project: Path) -> None:
    run(project, "make", "check")
    # The shipped configuration, with every variable it refers to, must load.
    package = next(p.name for p in (project / "src").iterdir())
    code = f"from {package}.config import get_settings; get_settings()"
    run(project, "uv", "run", "python", "-c", code, AGENTBURST_CONFIG="deploy/config.yaml")


def test_its_own_tests_pass(project: Path) -> None:
    run(project, "uv", "run", "--all-extras", "pytest", "tests/unit", "tests/integration", "-n", "3", "-q")
