# Task environment: https://github.com/python-humanize/humanize.git at 4.17.0 (a95004512dde4e8f0269946bb4af754382347441).
FROM python:3.12-slim@sha256:5b5fe805d367f8f5a359ded6ab2652b7f9a206453ee6ee789c0045ba6ec15016

RUN apt-get update \
 && apt-get install -y --no-install-recommends git ca-certificates less \
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# Fetch exactly the recorded base commit (no later history is present in the image).
RUN git init -q . \
 && git remote add origin https://github.com/python-humanize/humanize.git \
 && git fetch -q --depth 1 origin a95004512dde4e8f0269946bb4af754382347441 \
 && git checkout -q --detach FETCH_HEAD \
 && git remote remove origin \
 && test "$(git rev-parse HEAD)" = "a95004512dde4e8f0269946bb4af754382347441" \
 && git config --global user.email "agent@example.com" \
 && git config --global user.name "agent" \
 && git config --global --add safe.directory /app

# Work-in-progress starting state (variant_kind = "buggy_draft"): a colleague's unfinished implementation of the
# feature, left as uncommitted changes on top of the base commit (git diff shows it; history keeps one commit).
COPY start.patch /tmp/start.patch
RUN git apply --whitespace=nowarn /tmp/start.patch && rm /tmp/start.patch

# The repository's own test runner, and test dependencies, pinned.
ENV SETUPTOOLS_SCM_PRETEND_VERSION=4.17.0
RUN pip install --no-cache-dir -e . "pytest==9.0.2" "freezegun==1.5.1"

# Unprivileged account the verifier runs the test suite as.
RUN useradd --system --no-create-home --shell /usr/sbin/nologin grader

