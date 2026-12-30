"""Secret references are resolved by real secret stores."""

from __future__ import annotations

import os
from contextlib import nullcontext
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

from agentburst.adapters.secrets.providers import resolve_secrets
from agentburst.config import Settings
from tests.conftest import KEY
from tests.contract.containers import http_service

pytestmark = [pytest.mark.contract, pytest.mark.timeout(180)]
#% if cookiecutter.vault


async def test_vault_and_file_secrets(tmp_path: Any, monkeypatch: pytest.MonkeyPatch) -> None:
    server = (
        nullcontext(os.environ["TEST_VAULT_URL"])
        if "TEST_VAULT_URL" in os.environ
        else http_service(
            "hashicorp/vault:2.2.3",
            8200,
            "/v1/sys/health",
            env={"VAULT_DEV_ROOT_TOKEN_ID": "root"},
            cap_add=["IPC_LOCK"],
        )
    )
    with server as url:
        r = httpx.post(
            f"{url}/v1/secret/data/agentburst",
            headers={"X-Vault-Token": "root"},
            json={"data": {"pepper": "from-vault"}},
        )
        assert r.status_code == 200
        (tmp_path / "key").write_text(KEY + "\n")
        monkeypatch.setenv("MY_TOKEN", "root")
        raw: Any = {
            "vault": {"url": url, "token": "env:MY_TOKEN"},
            "auth": {"api_key_pepper": "vault:agentburst#pepper"},
            "security": {"encryption_key": f"file:{tmp_path}/key"},
            "database": {"url": "postgresql://u:p@h/d"},
        }
        s = await resolve_secrets(Settings(_env_file=None, **raw))
        assert s.auth.api_key_pepper.get_secret_value() == "from-vault"
        assert s.security.encryption_key.get_secret_value() == KEY
        assert s.database.url.get_secret_value() == "postgresql://u:p@h/d"
        raw["auth"] = {"api_key_pepper": "vault:agentburst#missing"}
        with pytest.raises(RuntimeError, match="no field"):
            await resolve_secrets(Settings(_env_file=None, **raw))
#% endif
#% if cookiecutter.aws_secrets


async def test_aws_secrets_manager(monkeypatch: pytest.MonkeyPatch) -> None:
    import boto3

    monkeypatch.setenv("AWS_ACCESS_KEY_ID", "test")
    monkeypatch.setenv("AWS_SECRET_ACCESS_KEY", "test")
    with http_service("motoserver/moto:5.2.4", 5000, "/moto-api/") as url:
        aws = boto3.client("secretsmanager", region_name="us-east-1", endpoint_url=url)
        aws.create_secret(Name="agentburst", SecretString='{"pepper": "from-aws"}')
        aws.create_secret(Name="plain", SecretString=KEY)
        raw: Any = {
            "aws_secrets": {"endpoint_url": url},
            "auth": {"api_key_pepper": "aws:agentburst#pepper"},
            "security": {"encryption_key": "aws:plain"},
        }
        s = await resolve_secrets(Settings(_env_file=None, **raw))
        assert s.auth.api_key_pepper.get_secret_value() == "from-aws"
        assert s.security.encryption_key.get_secret_value() == KEY
        raw["auth"] = {"api_key_pepper": "aws:agentburst#missing"}
        with pytest.raises(RuntimeError, match="no field"):
            await resolve_secrets(Settings(_env_file=None, **raw))
#% endif
#% if cookiecutter.azure_secrets or cookiecutter.gcp_secrets


class FakeStore:
    """These stores have no emulator, so only their client is replaced."""

    def __init__(self, *args: Any) -> None: ...

    def get_secret(self, name: str) -> Any:
        return SimpleNamespace(value='{"pepper": "from-azure"}')

    def access_secret_version(self, name: str) -> Any:
        assert name == "projects/p/secrets/agentburst/versions/latest"
        return SimpleNamespace(payload=SimpleNamespace(data=b"from-gcp"))
#% endif
#% if cookiecutter.azure_secrets


async def test_azure_key_vault(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("azure.keyvault.secrets.SecretClient", FakeStore)
    raw: Any = {"azure_secrets": {"url": "https://x.vault.azure.net"}, "auth": {"api_key_pepper": "azure:agentburst#pepper"}}
    s = await resolve_secrets(Settings(_env_file=None, **raw))
    assert s.auth.api_key_pepper.get_secret_value() == "from-azure"
#% endif
#% if cookiecutter.gcp_secrets


async def test_google_secret_manager(monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr("google.cloud.secretmanager_v1.SecretManagerServiceClient", FakeStore)
    raw: Any = {"gcp_secrets": {"project": "p"}, "auth": {"api_key_pepper": "gcp:agentburst"}}
    s = await resolve_secrets(Settings(_env_file=None, **raw))
    assert s.auth.api_key_pepper.get_secret_value() == "from-gcp"
#% endif
