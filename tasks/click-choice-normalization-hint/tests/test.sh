#!/bin/bash
# Harbor verifier. Harbor copies tests/ to /tests and runs this script after the agent.
# Only /logs/verifier/reward.txt matters; the exit code is ignored.
set -uo pipefail
mkdir -p /logs/verifier
echo 0 > /logs/verifier/reward.txt   # fail-safe: never leave the trial without a reward

cd /app
BASE=cf19179e8e2fd54c601378cec9e0d21bb12b6fb1

# Anti-tampering: restore the regression suite and test configuration to the base
# commit, and drop any test/config files the agent added. Source edits are kept.
git checkout -q "$BASE" -- tests pyproject.toml 2>/dev/null || true
git clean -qfdx -- tests 2>/dev/null || true
rm -f conftest.py pytest.ini tox.ini setup.cfg 2>/dev/null || true
find src -name conftest.py -delete 2>/dev/null || true

# Pip-installed pytest plugins could rewrite outcomes: load only our own collector.
export PYTEST_DISABLE_PLUGIN_AUTOLOAD=1

# Install the hidden feature tests.
cp /tests/feature/*.py tests/

python /tests/grade.py grade --repo /app \
  --f2p /tests/fail_to_pass.json --p2p /tests/pass_to_pass.json \
  --out-dir /logs/verifier
echo "final reward: $(cat /logs/verifier/reward.txt)"
exit 0
