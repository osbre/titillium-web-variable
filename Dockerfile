# static-to-variable and its Python engine, pinned to the versions the fonts were built with
FROM node:24.22.3-bookworm
RUN apt-get update && apt-get install -y --no-install-recommends python3 python3-venv curl ca-certificates \
    && rm -rf /var/lib/apt/lists/*
COPY --from=ghcr.io/astral-sh/uv:0.13.10 /uv /uvx /usr/local/bin/
RUN npm install -g static-to-variable@0.6.2
RUN mkdir /work && chown node /work
USER node
WORKDIR /work
