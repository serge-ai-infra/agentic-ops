.DEFAULT_GOAL := help
PYTHON ?= python3
ROLE := $(PYTHON) tools/aws-role.py
# TARGET=<name> [ENV=<name>] [DURATION=30m|1h|..|12h]
ARGS = $(if $(TARGET),--target $(TARGET)) $(if $(ENV),--env $(ENV)) $(if $(DURATION),--duration $(DURATION)) $(if $(REGIONS),--regions $(REGIONS))

help: ## Show commands
	@grep -E '^[a-z-]+:.*## ' $(MAKEFILE_LIST) | awk -F':.*## ' '{printf "  make %-11s %s\n", $$1, $$2}'
	@echo "  TARGET=<name> [ENV=<name>] picks the estate; DURATION=1h (15m..12h) is how long login lasts."

onboard: ## [TARGET=] [ENV=] [REGIONS=a,b]  Operator, once per account: sign-in, role, regions, profile; reconnects if connected
	@$(ROLE) onboard $(ARGS)

login: ## TARGET= [ENV=] [DURATION=1h]  Operator, daily: take the role; access ends after DURATION
	@$(ROLE) login $(ARGS)

check: ## [TARGET=] [ENV=]  Role works, infrastructure visible, data out of reach (agent may run it)
	@$(ROLE) check $(ARGS)

disconnect: ## TARGET= [ENV=]  Operator: remove profiles and session; delete the role on "yes"
	@$(ROLE) disconnect $(ARGS)

test: ## Run the tests (stdlib only)
	@$(PYTHON) -m unittest discover tests

.PHONY: help onboard login check disconnect test
