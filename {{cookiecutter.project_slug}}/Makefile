.PHONY: help update upgrade init dev{% if cookiecutter.playground %} chat{% endif %} up down logs check audit test contract e2e alerts eval openapi admin-key web k8s k8s-secrets{% if cookiecutter.code_review %} review{% endif %}{% if cookiecutter.openwiki %} wiki{% endif %}
#% if cookiecutter.kubernetes
# The cluster is always named, so that nothing reaches the wrong one.
K8S = kubectl --context $(or $(context),$(error say which cluster: context=<name from kubectl config get-contexts>))
NS = {{ cookiecutter.project_slug }}-$(or $(env),$(error say which environment: env=dev or env=production))
#% endif
help: ## Show the commands
	@grep -E '^[a-z0-9-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*## /\t/' | expand -t 12
init: ## Create .env, app.env and the secrets
	deploy/init.sh
dev: init ## Everything in one process and in memory, without Docker: make dev, or make dev reload=1; data=data/dev keeps the database, sqlite=1 needs no PostgreSQL
	uv run --all-extras python -m agentburst.dev $(if $(reload),--reload) $(if $(data),--data $(data)) $(if $(sqlite),--sqlite)
#% if cookiecutter.playground
chat: init ## Talk to the agent in the terminal, without Docker; data=data/dev keeps the conversations
	uv run --all-extras python -m agentburst.dev --chat $(if $(data),--data $(data)) $(if $(sqlite),--sqlite)
#% endif
up: init uv.lock ## Build and start everything
	docker compose up -d --build --wait
uv.lock:
	uv lock
down: ## Stop, keeping the data
	docker compose down
logs: ## Follow the application logs
	docker compose logs -f api worker{% if cookiecutter.web %} web{% endif %}

check: ## Lint, types and layer rules
	uv run --all-extras ruff check src tests && uv run --all-extras ruff format --check src tests && uv run --all-extras pyright && uv run --all-extras lint-imports
test: ## Unit and integration tests; TEST_SQLITE=1 or TEST_FILES=1 runs them on SQLite, or with state in folders
	uv run --all-extras pytest tests/unit tests/integration -n 6 -q
audit: ## Known holes in the packages
	uv audit --frozen --no-dev
#% if cookiecutter.web
	cd web && npm audit --omit=dev
#% endif
update: ## Move the harness packages to their newest releases, as the weekly workflow does
	uv run --no-project scripts/update_packages.py
upgrade: ## Bring in what changed in the template, on a branch; make upgrade set=mcp=true changes an option
	uv run --no-project scripts/upgrade.py $(if $(to),--to $(to)) $(if $(set),--set $(set))
#% if cookiecutter.code_review
review: ## Review what changed since main with a language model: make review, or make review base=v1.2
	ocr review --from $(or $(base),main)
#% endif
#% if cookiecutter.openwiki
wiki: ## Update the wiki about the code in openwiki/
	OPENWIKI_TELEMETRY_DISABLED=1 openwiki code --update
#% endif
contract: ## Every adapter against its real service (slow)
	uv run --all-extras pytest tests/contract -q
e2e: ## Against the running stack
	E2E_URL=http://127.0.0.1:$${API_PORT:-8000} uv run --all-extras pytest tests/e2e -q
#% if cookiecutter.monitoring
alerts: ## Test the Prometheus rules
#% if cookiecutter.kubernetes
	@{ sed -n '/^spec:/q;p' kubernetes/monitoring/rules.yaml; echo spec:; sed 's/^./  &/' deploy/prometheus/alerts.yml; } > rules.tmp && mv rules.tmp kubernetes/monitoring/rules.yaml
#% endif
	docker run --rm -v ./deploy/prometheus:/r:ro -w /r --entrypoint promtool prom/prometheus:v3.13.4 test rules alerts_test.yml
#% endif
#% if cookiecutter.evals
eval: ## Ask the default agent the evaluation questions
	docker compose exec -T api agentburst-admin eval
#% endif
#% if cookiecutter.kubernetes
k8s-secrets: init ## Kubernetes: create the Secrets from deploy/secrets and app.env: make k8s-secrets env=dev context=kind-kind
	$(K8S) create namespace $(NS) --dry-run=client -o yaml | $(K8S) apply -f -
	$(K8S) -n $(NS) create secret generic app-secrets --from-file=deploy/secrets --dry-run=client -o yaml | $(K8S) apply -f -
	$(K8S) -n $(NS) create secret generic app-env --from-env-file=app.env --dry-run=client -o yaml | $(K8S) apply -f -
k8s: ## Kubernetes: deploy without Argo CD: make k8s env=dev context=kind-kind
	$(K8S) -n $(NS) delete job migrate --ignore-not-found # a job cannot be changed
	$(K8S) apply --server-side -k kubernetes/$(env)
	$(K8S) -n $(NS) rollout status deploy --timeout=15m
#% endif
admin-key: ## Create an administrator key and print it once: make admin-key n=alex
	docker compose exec -T api agentburst-admin create-key "$(n)" --scope admin
#% if cookiecutter.web
openapi: ## Write the API description and the web client's types
	uv run --all-extras agentburst-admin openapi > web/openapi.json
	cd web && npx -y -p openapi-typescript@7.13 -p typescript@5 openapi-typescript openapi.json -o src/lib/schema.d.ts
web: ## Run the web application with reload, against the running API
	cd web && npm install && API_URL=http://127.0.0.1:$${API_PORT:-8000} API_KEY_FILE=../deploy/secrets/web_api_key SESSION_SECRET_FILE=../deploy/secrets/web_session_secret npm run dev
#% endif
