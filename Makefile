# TaskMint: one-command entry points. Needs Python 3.12+, git; Docker + harbor==0.25.0 for `validate`.
PY ?= python
TASKS ?= tasks
T ?= tasks/click-prompt-auto-strip-whitespace

.PHONY: help setup test check recheck validate oracle report claims generate generate-hard demo docker-image docker-test

help:            ## list targets
	@grep -E '^[a-z-]+:.*##' $(MAKEFILE_LIST) | sed 's/:.*##/\t/'

setup:           ## install the (tiny) dependency set
	$(PY) -m pip install -r requirements.txt

test:            ## factory unit tests (reward rule, canaries, hardening, failover, README numbers)
	$(PY) -m pytest factory_tests -q -p no:cacheprovider

check: test      ## what CI runs on every push
	$(PY) -m taskmint.claims --check

recheck:         ## re-run every host gate on one task: make recheck T=tasks/<task>
	$(PY) -m taskmint recheck $(T)

validate:        ## full Harbor matrix in Docker: calibration, nop/oracle, cheat battery
	$(PY) -m taskmint validate $(TASKS)

oracle:          ## one Harbor oracle run: make oracle T=tasks/<task>
	harbor run -p $(T) -a oracle -k 1 -o jobs -y

report:          ## evidence report, dataset card, dashboard data, README numbers
	$(PY) -m taskmint report && $(PY) -m taskmint.claims

generate:        ## generate new tasks (needs API keys in .env)
	$(PY) -m taskmint generate --n 6 --candidates 14 --seed demo --out work/out

generate-hard:   ## larger tasks, gated on reference-patch size (then measured by solve rates)
	$(PY) -m taskmint generate --n 4 --candidates 10 --seed hard-demo --difficulty hard --avoid-shipped --out work/hard-out

demo:            ## rebuild a shipped task offline from the replay cache (no API key, ~15 min)
	$(PY) -m taskmint.demo

docker-image:    ## the factory in a container (no local Python needed)
	docker build -t taskmint .

docker-test: docker-image  ## unit tests + README check inside the container
	docker run --rm taskmint make check
