#!/bin/bash
# Oracle: apply the reference implementation (solution/solution.patch) to /app.
set -euo pipefail
cd /app
git apply --verbose --whitespace=nowarn /solution/solution.patch
