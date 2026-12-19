.DEFAULT_GOAL := help
PYTHON ?= python3
ROLE := $(PYTHON) tools/aws-role.py
# TARGET=<name> [ENV=<name>] [DURATION=30m|1h|..|12h]
ARGS = $(if $(TARGET),--target $(TARGET)) $(if $(ENV),--env $(ENV)) $(if $(DURATION),--duration $(DURATION)) $(if $(REGIONS),--regions $(REGIONS))

help: ## Show commands
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-11s %s\n", $$1, $$2}'
	@echo "  TARGET=<name> [ENV=<name>] picks the estate; DURATION=1h (15m..12h) is how long login lasts; SCAN=0 skips its scan."

onboard: ## [TARGET=] [ENV=] [REGIONS=a,b]  Operator, once per account: sign-in, role, regions, profile; reconnects if connected
	@$(ROLE) onboard $(ARGS)

login: ## TARGET= [ENV=] [DURATION=1h] [SCAN=0] [LOGS=1]  Operator, daily: take the role, then scan; access ends after DURATION
	@$(ROLE) login $(ARGS) $(if $(filter 0,$(SCAN)),--no-scan) $(if $(filter 1,$(LOGS)),--logs)

logs: ## TARGET= [ENV=]  Operator: choose which logs the agent may read; off until then, opened by login LOGS=1
	@$(ROLE) logs $(ARGS)

check: ## [TARGET=] [ENV=]  Role works, infrastructure visible, data out of reach (agent may run it)
	@$(ROLE) check $(ARGS)

scan: ## [TARGET=] [ENV=]  Scan the account's VPCs into source/<target>/map/; run again to rescan (agent may run it)
	@$(PYTHON) tools/aws-scan.py $(if $(TARGET),--target $(TARGET)) $(if $(ENV),--env $(ENV))

disconnect: ## TARGET= [ENV=]  Operator: remove profiles and session; delete the role on "yes"
	@$(ROLE) disconnect $(ARGS)

hooks: ## Operator, once per clone: turn on hooks/pre-commit (refuses target data, credentials, real ids)
	@git config core.hooksPath hooks && echo "OK    pre-commit hook active (core.hooksPath = hooks)"

test: ## Run the tests (stdlib only)
	@$(PYTHON) -m unittest discover tests

.PHONY: help onboard login logs check scan disconnect hooks test
