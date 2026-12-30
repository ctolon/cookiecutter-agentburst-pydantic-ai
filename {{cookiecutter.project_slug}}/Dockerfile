FROM ghcr.io/astral-sh/uv:0.12 AS uv

FROM python:{{ cookiecutter.python_version }}-slim AS build
COPY --from=uv /uv /bin/uv
ENV UV_COMPILE_BYTECODE=1 UV_LINK_MODE=copy UV_PYTHON_DOWNLOADS=never
WORKDIR /app
# Every adapter by default. For a smaller image name what deploy/config.yaml uses: --build-arg EXTRAS="--extra nats --extra milvus"
ARG EXTRAS="--all-extras"
COPY pyproject.toml uv.lock README.md ./
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev $EXTRAS --no-install-project
COPY src ./src
RUN --mount=type=cache,target=/root/.cache/uv uv sync --frozen --no-dev $EXTRAS --no-editable

FROM python:{{ cookiecutter.python_version }}-slim
ARG APP_UID={{ cookiecutter.app_uid }}
RUN apt-get update && apt-get upgrade -y && rm -rf /var/lib/apt/lists/* # current system packages
#% if cookiecutter.rag
RUN useradd --uid $APP_UID --no-create-home app && mkdir -p /data/files && chown app /data/files
#% else
RUN useradd --uid $APP_UID --no-create-home app
#% endif
#% if cookiecutter.sandbox in ["microvm", "microsandbox"]
RUN mkdir /var/lib/sandbox && chown app /var/lib/sandbox
#% endif
#% if cookiecutter.sandbox in ["kubernetes", "all"]
COPY --from=registry.k8s.io/kubectl:v1.38.0 /bin/kubectl /usr/local/bin/kubectl
#% endif
COPY --from=build /app/.venv /app/.venv
ENV PATH=/app/.venv/bin:$PATH PYTHONUNBUFFERED=1 PYDANTIC_AI_NO_BANNER=1
USER $APP_UID
WORKDIR /app
EXPOSE 8000 9464
CMD ["agentburst-api"]
