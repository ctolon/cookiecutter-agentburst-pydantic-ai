#% set p = cookiecutter
# Kubernetes

Plain manifests, put together with kustomize. The application reads the same `deploy/config.yaml` as in Compose; each environment overrides values in its `settings.env`.

| Folder | What |
|---|---|
| `kubernetes/base` | API, worker{% if p.web %}, web application{% endif %}, migration job, network policies |
| `kubernetes/dev` | the base with PostgreSQL, Redis and the other servers, for a local cluster |
| `kubernetes/production` | the base with autoscaling, disruption budgets and an ingress; the servers are yours |
| `kubernetes/argocd` | the Argo CD application |
#% if p.monitoring
| `kubernetes/monitoring` | metrics, alerts and dashboard for the Prometheus Operator |
#% endif
#% if p.sandbox in ["kubernetes", "all"]
| `kubernetes/sandbox` | pods for the commands of agents from agent-sandbox, [sandbox.md](sandbox.md) |
#% endif
#% if p.sandbox in ["pod", "all"]
| `kubernetes/sandbox-pods` | ordinary pods for the commands of agents, [sandbox.md](sandbox.md) |
#% endif
| `kubernetes/workers` | one Deployment for each role of the worker instead of one for all |

## A local cluster

```sh
docker compose build
kind load docker-image agentburst-backend{% if p.web %} agentburst-web{% endif %}      # or: k3d image import …
make k8s-secrets env=dev context=kind-kind        # from deploy/secrets and app.env
make k8s env=dev context=kind-kind
kubectl --context kind-kind -n agentburst-dev port-forward svc/{{ "web 3100:3000" if p.web else "api 8000:8000" }}
```

## Production with Argo CD

1. Push the images to your registry{% if p.github_actions %}; the workflow `release` does it for every tag `v1.2.3`{% endif %}. Name them in `kubernetes/production/kustomization.yaml`.
2. Fill in `settings.env`{% if p.web %}, `web.env`{% endif %} and `ingress.yaml`. The pods refuse to start with the development settings, such as the {{ "scripted model" if p.llm_provider == "fake" else "missing encryption key" }}.
3. Create the namespace `agentburst-production` and the two Secrets in it, by hand or with `external-secrets.yaml`:

| Secret | Keys |
|---|---|
| `app-secrets`, read as files | `database_url`, `api_key_pepper`, `encryption_key`{% if p.web %}, `web_api_key`, `web_session_secret`{% endif %}{% if p.sandbox in ["opensandbox", "all"] %}, `sandbox_api_key`{% endif %} |
| `app-env`, read as environment variables | the keys of `app.env.example`{% if p.web %}, `OIDC_CLIENT_SECRET`{% endif %}, and every setting that holds a password, such as `REDIS__URL` |

`deploy/init.sh` writes valid values for the first one into `deploy/secrets`; replace `database_url`. **Back up `encryption_key`**: without it conversations cannot be opened.

4. Set the address of the repository in `kubernetes/argocd/application.yaml` and apply it.

A new version is a new `newTag` in Git. Without Argo CD: `make k8s env=production context=…`.

When a Secret changes, restart the pods: `kubectl rollout restart deploy`. A changed setting does that by itself.

## Migrations

The job `migrate` runs in every sync, after the configuration and before the new pods. If it fails, the sync stops and the old pods keep running. In production it is tried twice; Argo CD picks up a corrected commit at its next retry. Pods of a new version also wait for their schema by themselves (`agentburst-admin wait`), so `kubectl apply` works in any order.

The old version still runs while the schema changes, so a migration must not break it: first add what is new, and remove the old column in a later release. That also makes going back possible. The job never downgrades; an older version accepts a newer schema.

## What runs where

```mermaid
flowchart TB
  user([Users]) --> ingress[Ingress]
  subgraph ns [Namespace agentburst-production]
#% if p.web
    web[web] --> api
#% endif
    api[api<br/>autoscaled] 
    worker[worker]
    migrate[Job: migrate<br/>before every version]
#% if p.sandbox in ["pod", "all"]
    api & worker -. exec .-> pods[Sandbox pods]
#% endif
  end
#% if p.web
  ingress --> web
#% else
  ingress --> api
#% endif
  api & worker & migrate --> pg[(PostgreSQL)]
  api & worker --> others[({{ p.queue }}, {{ p.event_bus }}{% if p.rag %},<br/>{{ p.vector_store }}, {{ p.file_storage }}{% endif %})]
```

## Good to know

- The containers run as user {{ p.app_uid }}. Some clusters and network file systems want another number: build the image with `--build-arg APP_UID=…` and write the same number in `runAsUser`, `runAsGroup` and `fsGroup` of `base/api.yaml`, `base/migrate.yaml` and `base/worker/worker.yaml`. The template option `app_uid` does both.
- Policies need a network plugin that enforces them (Calico, Cilium, k3s). Going out is not limited, because models and tools are out there.
#% if p.web
- Only the web application has an ingress. For other callers of the API add an ingress and a rule in `base/network-policy.yaml`. Limit `/admin` and `/api/staff*` to your internal network.
#% endif
#% if p.rag and p.file_storage == "filesystem"
- Uploaded files need a storage class with `ReadWriteMany`. With object storage (`STORAGE__BACKEND`) delete `base/files.yaml` and the volume `files`.
#% endif
#% if p.sandbox in ["docker", "opensandbox", "openshell", "microvm", "microsandbox"]
- The sandbox `{{ p.sandbox }}` needs {{ "/dev/kvm, which pods do not get" if p.sandbox in ["microvm", "microsandbox"] else "Docker, which nodes do not have" }}, so it is not part of these manifests. {{ "Point `sandbox.url` at a server outside of the cluster" if p.sandbox in ["opensandbox", "openshell"] else "Use a remote sandbox" }}, or create the project with `sandbox=pod` or `sandbox=kubernetes`.
#% endif
- The API scales by CPU. The worker has a fixed number of pods; to scale it by the length of the queue use KEDA. With the component `../workers`, first in the list, each role has its own Deployment, and `replicas` names `worker-runs`.
