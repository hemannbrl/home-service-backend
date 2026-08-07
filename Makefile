# Turnkey ops for the production (Docker Compose on a VM) deployment.
# Run these ON THE VM from /opt/home_service unless noted. `make help` lists targets.
COMPOSE      := docker compose -f docker-compose.prod.yml
COMPOSE_STG  := docker compose -f docker-compose.prod.yml -f docker-compose.staging.yml
COMPOSE_FNL  := docker compose -f docker-compose.prod.yml -f docker-compose.funnel.yml

.DEFAULT_GOAL := help
.PHONY: help verify build deploy deploy-staging deploy-funnel migrate logs ps backup-now restore-drill smoke tag down

help: ## List available targets
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) \
		| awk 'BEGIN{FS=":.*?## "}{printf "  \033[36m%-16s\033[0m %s\n", $$1, $$2}'

verify: ## Fail-fast prod config audit (Django deploy checks — run before first deploy)
	$(COMPOSE) run --rm --no-deps backend python manage.py check --deploy --fail-level WARNING

build: ## Build all images locally
	$(COMPOSE) build

deploy: ## Pull tagged images, run migrations, roll all services (zero-downtime)
	$(COMPOSE) pull
	$(COMPOSE) up -d --no-deps backend   # migrations run via entrypoint (RUN_MIGRATIONS=true)
	$(COMPOSE) up -d
	docker image prune -f

deploy-staging: ## Deploy the staging overlay
	$(COMPOSE_STG) pull && $(COMPOSE_STG) up -d

deploy-funnel: ## Free always-on: build + roll the stack behind Tailscale Funnel (see deploy/FREE_ALWAYS_ON.md)
	$(COMPOSE_FNL) build
	$(COMPOSE_FNL) up -d
	docker image prune -f
	@echo "Now expose it:  sudo tailscale funnel 8080"

migrate: ## Run DB migrations only
	$(COMPOSE) run --rm --no-deps backend python manage.py migrate --noinput

logs: ## Tail logs (usage: make logs S=backend)
	$(COMPOSE) logs -f --tail=100 $(S)

ps: ## Show running services
	$(COMPOSE) ps

backup-now: ## Trigger an immediate DB backup to S3
	$(COMPOSE) run --rm backup /usr/local/bin/pg_backup.sh

restore-drill: ## Print the restore-drill procedure (run it quarterly)
	@echo "See deploy/RUNBOOK.md → 'Backup & restore drill'. Restore into a SCRATCH db, never prod."

smoke: ## Post-deploy smoke test (usage: make smoke SITE=https://app.example.com)
	./deploy/smoke-test.sh $(SITE)

tag: ## Cut a release tag to trigger CI build+deploy (usage: make tag V=v1.0.0)
	@test -n "$(V)" || (echo "set V=vX.Y.Z" && exit 1)
	git tag $(V) && git push origin $(V)

down: ## Stop all services (keeps volumes)
	$(COMPOSE) down
