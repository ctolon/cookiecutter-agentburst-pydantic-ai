"""A project made of an old state of the template gets the new one, and keeps what was changed in it."""

from __future__ import annotations

import json
import shutil
import subprocess
from pathlib import Path

import pytest

TEMPLATE = Path(__file__).parent.parent
INSIDE = "{" + "{cookiecutter.project_slug}" + "}"
OPTIONS = ["project_name=Demo", "project_slug=demo", "queue=postgres", "event_bus=redis", "rag=false", "web=false", "kubernetes=false", "mcp=false"]


def run(*command: str, cwd: Path, code: int = 0) -> str:
    done = subprocess.run(command, cwd=cwd, capture_output=True, text=True)
    assert done.returncode == code, f"{done.stdout}\n{done.stderr}"
    return done.stdout + done.stderr


def git(cwd: Path, *args: str) -> str:
    return run("git", "-c", "user.name=t", "-c", "user.email=t@localhost", *args, cwd=cwd)


def save(cwd: Path, text: str) -> None:
    git(cwd, "add", "-A")
    git(cwd, "commit", "-q", "-m", text)


def change(file: Path, old: str, new: str) -> None:
    text = file.read_text()
    assert old in text
    file.write_text(text.replace(old, new, 1))


@pytest.fixture(scope="module")
def made(tmp_path_factory: pytest.TempPathFactory) -> Path:
    folder = tmp_path_factory.mktemp("upgrade")
    template = folder / "template"
    shutil.copytree(TEMPLATE, template, ignore=shutil.ignore_patterns(".git", "node_modules", "__pycache__", ".venv", ".pytest_cache"))
    git(template, "init", "-q", "-b", "main")
    save(template, "one")
    run("uvx", "cookiecutter", "--no-input", "template", *OPTIONS, cwd=folder)  # as in the README: a relative path
    project = folder / "demo"
    git(project, "init", "-q", "-b", "main")
    git(project, "config", "user.name", "t")
    git(project, "config", "user.email", "t@localhost")
    save(project, "start")
    return project


def upgrade(project: Path, *args: str, code: int = 0) -> str:
    return run("python3", "scripts/upgrade.py", *args, cwd=project, code=code)


def test_the_whole_way(made: Path) -> None:
    template, record = made.parent / "template", json.loads((made / ".template.json").read_text())
    assert record["answers"]["queue"] == "postgres" and record["answers"]["rag"] is False and len(record["commit"]) == 40
    assert "none" in upgrade(made, "--check")

    # both sides change different places of one file; the project deletes one file and adds another
    change(made / "README.md", "# Demo", "# Our own title")
    (made / "docs/how-to/add-a-plugin.md").unlink()
    (made / "src/demo/own.py").write_text("MINE = 1\n")
    save(made, "ours")
    source = template / INSIDE
    (source / "docs/new-page.md").write_text("# New\n")
    with (source / "README.md").open("a") as f:
        f.write("\nA new last line.\n")
    save(template, "two")
    assert "two" in upgrade(made, "--check", code=1)
    (made / "loose.txt").write_text("x")
    assert "commit or stash" in upgrade(made, code=1)
    (made / "loose.txt").unlink()
    upgrade(made)
    text = (made / "README.md").read_text()
    assert "# Our own title" in text and "A new last line." in text
    assert (made / "docs/new-page.md").exists() and (made / "src/demo/own.py").exists() and not (made / "docs/how-to/add-a-plugin.md").exists()
    assert git(made, "branch", "--show-current").startswith("template-") and not git(made, "status", "--porcelain")
    assert json.loads((made / ".template.json").read_text())["commit"] == git(template, "rev-parse", "HEAD").strip()
    assert not git(made, "diff", "--name-only", "main", "--", "src")  # nothing else moved

    # an option that was left out at first
    assert "no option nope" in upgrade(made, "--set", "nope=1", code=1)
    assert "cannot be changed" in upgrade(made, "--set", "project_slug=x", code=1)
    assert not (made / "docs/how-to/add-an-mcp-server.md").exists()
    upgrade(made, "--set", "mcp=true")
    assert (made / "docs/how-to/add-an-mcp-server.md").exists() and "# Our own title" in (made / "README.md").read_text()
    assert json.loads((made / ".template.json").read_text())["answers"]["mcp"] is True

    # both sides change the same line
    change(made / "docs/new-page.md", "# New", "# New, by us")
    save(made, "ours again")
    (source / "docs/new-page.md").write_text("# New, by the template\n")
    save(template, "three")
    assert "docs/new-page.md" in upgrade(made, code=2)
    marked = (made / "docs/new-page.md").read_text()
    assert "<<<<<<<" in marked and "by us" in marked and "by the template" in marked


def test_nothing_is_committed_when_git_cannot_apply_the_changes(made: Path) -> None:
    template = made.parent / "template"
    with (made / ".gitignore").open("a") as f:
        f.write("docs/in-the-way.md\n")
    save(made, "before")
    before, branch = git(made, "rev-parse", "HEAD"), git(made, "branch", "--show-current")
    (made / "docs/in-the-way.md").write_text("ours, and git does not know it\n")
    (template / INSIDE / "docs/in-the-way.md").write_text("theirs\n")
    save(template, "in the way")
    assert "nothing was changed" in upgrade(made, code=1)
    assert git(made, "rev-parse", "HEAD") == before and git(made, "branch", "--show-current") == branch
    assert (made / "docs/in-the-way.md").read_text().startswith("ours")
    (made / "docs/in-the-way.md").unlink()

    (template / INSIDE / "docs/how-to/one-more.md").write_text("theirs\n")
    save(template, "one more")
    (made / "docs/how-to").chmod(0o555)  # git can write nothing here
    try:
        assert "could not apply" in upgrade(made, code=1)
    finally:
        (made / "docs/how-to").chmod(0o755)
    assert git(made, "rev-parse", "HEAD") == before and git(made, "branch", "--show-current") == branch
    assert not git(made, "status", "--porcelain") and not git(made, "branch", "--list", f"template-{git(template, 'rev-parse', 'HEAD')[:10]}*")
