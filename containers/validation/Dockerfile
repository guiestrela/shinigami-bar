FROM docker.io/library/python:3.13-slim-bookworm

RUN apt-get update \
    && apt-get install --no-install-recommends -y bash git jq ruby \
    && ln -s /usr/local/bin/python3 /usr/bin/python3 \
    && rm -rf /var/lib/apt/lists/*

COPY run-contract-tests /usr/local/bin/run-contract-tests

ENTRYPOINT ["/bin/sh", "/usr/local/bin/run-contract-tests"]
