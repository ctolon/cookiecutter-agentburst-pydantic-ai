#!/bin/sh
# Creates .env, app.env and random secrets. Existing files are kept, so it is safe to run again.
set -eu
cd "$(dirname "$0")/.."
umask 077
mkdir -p deploy/secrets
chmod 700 deploy/secrets # the files are readable inside the containers, the folder keeps other host users out
secret() { [ -s "deploy/secrets/$1" ] || { printf %s "$2" > "deploy/secrets/$1"; chmod 644 "deploy/secrets/$1"; }; }
secret postgres_password "$(openssl rand -hex 24)"
secret database_url "postgresql://agentburst:$(cat deploy/secrets/postgres_password)@postgres:5432/agentburst"
secret api_key_pepper "$(openssl rand -hex 32)"
secret encryption_key "$(openssl rand -base64 32)"
#% if cookiecutter.sandbox in ["opensandbox", "all"]
secret sandbox_api_key "$(openssl rand -hex 32)"
# Docker Desktop reaches published ports on 127.0.0.1, Linux on the address of the default bridge.
bridge=127.0.0.1
[ "$(uname)" != Linux ] || bridge=$(ip -4 -o addr show docker0 2>/dev/null | sed 's|.*inet \([0-9.]*\).*|\1|')
secret opensandbox.toml "$(sed "s|@KEY@|$(cat deploy/secrets/sandbox_api_key)|; s|@BRIDGE@|${bridge:-172.17.0.1}|" deploy/opensandbox.toml)"
#% endif
#% if cookiecutter.sandbox in ["kubernetes", "pod", "all"]
[ -e deploy/secrets/kubeconfig ] || : > deploy/secrets/kubeconfig # fill it as docs/sandbox.md says
chmod 644 deploy/secrets/kubeconfig
#% endif
#% if cookiecutter.sandbox in ["openshell", "all"]
mkdir -p data/openshell
dir="$PWD/data/openshell"
[ "$(printf %s "$dir" | wc -c)" -le 65 ] || echo "OpenShell cannot start here: $dir is too long for its socket, 65 characters at most" >&2
[ -e data/openshell/gateway.toml ] || sed "s|@DIR@|$PWD/data/openshell|" deploy/openshell.toml > data/openshell/gateway.toml
#% endif
#% if cookiecutter.web
secret web_api_key "abk_$(openssl rand -hex 6)_$(openssl rand -hex 24)"
secret web_session_secret "$(openssl rand -hex 32)"
#% endif
if [ ! -f .env ]; then
  cp .env.example .env
#% if cookiecutter.sandbox in ["microvm", "microsandbox"]
  sed -i.bak "s|^KVM_GID=\$|KVM_GID=$(stat -c %g /dev/kvm 2>/dev/null || echo 0)|" .env
#% endif
#% if cookiecutter.sandbox in ["openshell", "all"]
  sed -i.bak "s|^OPENSHELL_DIR=\$|OPENSHELL_DIR=$PWD/data/openshell|" .env
#% endif
#% if cookiecutter.sandbox in ["docker", "all"]
  sed -i.bak "s|^DOCKER_GID=\$|DOCKER_GID=$(stat -c %g /var/run/docker.sock 2>/dev/null || echo 0)|" .env
#% endif
#% if cookiecutter.langfuse or cookiecutter.monitoring or cookiecutter.vault or cookiecutter.web_search == "searxng"
  for name in{% if cookiecutter.langfuse %} LANGFUSE_SECRET_KEY LANGFUSE_PASSWORD LANGFUSE_ENCRYPTION_KEY{% endif %}{% if cookiecutter.monitoring %} GRAFANA_PASSWORD{% endif %}{% if cookiecutter.vault %} VAULT_DEV_TOKEN{% endif %}{% if cookiecutter.web_search == "searxng" %} SEARXNG_SECRET{% endif %}; do
    sed -i.bak "s|^$name=\$|$name=$(openssl rand -hex 32)|" .env
  done
#% endif
#% if cookiecutter.langfuse
  sed -i.bak "s|^LANGFUSE_SECRET_KEY=|&sk-lf-|" .env # Langfuse insists on this prefix
#% endif
  rm -f .env.bak
fi
[ -f app.env ] || cp app.env.example app.env
echo "ready: docker compose up -d --build"
