# Elegance developer commands. Run `make help`.
# On Windows, run these from WSL2 (Ubuntu) with Docker Desktop's WSL integration on.

SERVICES      := web catalog cart orders users notifications
PY_SERVICES   := catalog cart orders users notifications
DEPLOYMENTS   := $(SERVICES) orders-worker
CLUSTER       := elegance
TAG           ?= dev
PY            ?= python3
K8S_VERSION   ?= 1.34.0

.DEFAULT_GOAL := help
.PHONY: help setup web-setup web-check web-dev e2e lint fmt test validate secrets build kind-up kind-down load deploy status smoke port-forward clean

help: ## Show this help
	@grep -hE '^[a-zA-Z0-9_-]+:.*?## ' $(MAKEFILE_LIST) | awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-14s\033[0m %s\n", $$1, $$2}'

setup: ## Install dev tooling and the shared library (use a virtualenv)
	$(PY) -m pip install -r requirements-dev.txt -e libs/elegance_common
	@for s in $(PY_SERVICES); do $(PY) -m pip install -r services/$$s/requirements.txt; done

web-setup: ## Install the storefront's Node dependencies (Node 22)
	cd services/web && npm ci

web-check: ## Typecheck, test and build the storefront
	cd services/web && npm run typecheck && npm test && npm run build

web-dev: ## Run the storefront on http://localhost:3000 against services on localhost (see docs/local-dev.md)
	cd services/web && npm run dev

lint: ## Lint and format-check all Python
	ruff check .
	ruff format --check .

fmt: ## Auto-format all Python
	ruff check --fix .
	ruff format .

test: ## Run every test suite (Postgres tests need TEST_DATABASE_URL or a local Postgres)
	cd libs/elegance_common && $(PY) -m pytest -q
	@set -e; for s in $(PY_SERVICES); do echo "== $$s"; (cd services/$$s && $(PY) -m pytest -q); done

secrets: ## Generate random local secrets for the kind overlay (git-ignored)
	./scripts/local-secrets.sh

validate: secrets ## Render Kustomize overlays and validate against the Kubernetes schema
	kustomize build deploy/k8s/overlays/local | kubeconform -strict -summary -kubernetes-version $(K8S_VERSION)

build: ## Build all service images (TAG=dev)
	docker build -f docker/web.Dockerfile --build-arg VERSION=$(TAG) -t elegance/web:$(TAG) .
	@set -e; for s in $(PY_SERVICES); do \
	  docker build -f docker/python-service.Dockerfile --build-arg SERVICE=$$s --build-arg VERSION=$(TAG) -t elegance/$$s:$(TAG) . ; \
	done

kind-up: ## Create the local 3-zone kind cluster
	@kind get clusters | grep -qx $(CLUSTER) || kind create cluster --config deploy/kind/cluster.yaml
	kubectl get nodes -L topology.kubernetes.io/zone

kind-down: ## Delete the local cluster
	kind delete cluster --name $(CLUSTER)

load: ## Load locally built images into kind
	@for s in $(SERVICES); do kind load docker-image elegance/$$s:$(TAG) --name $(CLUSTER); done

deploy: secrets ## Apply the local overlay and wait for rollouts
	kubectl apply -k deploy/k8s/overlays/local
	kubectl -n elegance rollout status statefulset/postgres --timeout=180s
	@for d in $(DEPLOYMENTS); do kubectl -n elegance rollout status deploy/$$d --timeout=180s; done

status: ## Show pods with their node and zone
	./scripts/pod-zones.sh elegance

smoke: ## Hit every service through a temporary port-forward
	./scripts/smoke.sh

e2e: ## Shop end to end through the storefront's APIs: browse, bag, checkout, events (needs port-forward)
	$(PY) scripts/e2e.py

port-forward: ## Expose the storefront on http://localhost:8080 (Ctrl+C to stop)
	kubectl -n elegance port-forward svc/web 8080:80

clean: ## Remove caches
	find . -type d \( -name __pycache__ -o -name .pytest_cache -o -name .ruff_cache -o -name '*.egg-info' \) -prune -exec rm -rf {} +
