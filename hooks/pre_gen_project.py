"""Checks the answers before anything is written."""

import re
import sys

name = {{ cookiecutter.project_name|tojson }}
slug, package = {{ cookiecutter.project_slug|tojson }}, {{ cookiecutter.package_name|tojson }}
problems = []
if not name.strip() or re.search(r"[\"<>{}\\`]", name):
    problems.append('project_name must not contain " < > { } ` or a backslash')
if not re.fullmatch(r"[a-z][a-z0-9]*(-[a-z0-9]+)*", slug):
    problems.append(f"project_slug '{slug}': use lower-case letters, digits and single hyphens")
if not re.fullmatch(r"[a-z][a-z0-9_]*", package) or package in ("tests", "src", "a2a", "docker", "mcp", "pydantic_ai", "temporalio"):
    problems.append(f"package_name '{package}' is not usable as a Python package name")
if not re.fullmatch(r"[1-9][0-9]{0,8}", "{{ cookiecutter.app_uid }}"):
    problems.append("app_uid must be a number above 0")
if {{ cookiecutter.long_term_memory }} and "{{ cookiecutter.agent_files }}" != "persistent":
    problems.append("long_term_memory needs agent_files=persistent")
if problems:
    sys.exit("\n".join(problems))
