# The TaskMint factory itself (not a task image: task images live in tasks/<task>/environment/).
#   docker build -t taskmint . && docker run --rm taskmint make check
# Generation needs API keys: docker run --rm --env-file .env -v "$PWD/work:/app/work" taskmint make generate
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends git make ca-certificates \
    && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["make", "help"]
