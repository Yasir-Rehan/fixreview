# fixreview tester image: everything pinned, nothing installed on the host.
#   docker build -t fixreview .
#   docker run --rm -v "$PWD:/work" -v fixreview-clones:/clones -v fixreview-ws:/ws fixreview run <manifest.toml>
# The target repo's code (forge build/test, Slither, install steps) runs inside this throwaway container.
# Linux (Debian 12, x86-64) is the reference platform: this is the same stack the Linux results were produced on.
# Always linux/amd64 (official solc and Foundry builds); Apple Silicon Macs run it under emulation.
FROM --platform=linux/amd64 python:3.13-slim-bookworm@sha256:f0fa218d5b06f9b9235024fa061cde2cb141f726de52134471053d2d9b5324a3

RUN apt-get update && apt-get install -y --no-install-recommends git curl ca-certificates nodejs npm \
    && rm -rf /var/lib/apt/lists/*

# Foundry 1.10.1: official release asset, digest checked
ARG FOUNDRY_VERSION=v1.10.1
ARG FOUNDRY_SHA256=577ba5548f74748c7e75bd324a98084b8812b1a34001b5c9527c832975ad06bc
ENV FOUNDRY_DIR=/opt/foundry
RUN curl -fsSL -o /tmp/foundry.tgz "https://github.com/foundry-rs/foundry/releases/download/${FOUNDRY_VERSION}/foundry_${FOUNDRY_VERSION}_linux_amd64.tar.gz" \
    && echo "${FOUNDRY_SHA256}  /tmp/foundry.tgz" | sha256sum -c - \
    && mkdir -p /opt/foundry/bin && tar -xzf /tmp/foundry.tgz -C /opt/foundry/bin && rm /tmp/foundry.tgz \
    && /opt/foundry/bin/forge --version

# Slither 0.11.3 in its own venv (AGPL-3.0; fixreview only runs it as an external process)
RUN python -m venv /opt/slither-venv \
    && /opt/slither-venv/bin/pip install --no-cache-dir slither-analyzer==0.11.3 crytic-compile==0.3.11 \
    && pip install --no-cache-dir pytest==8.4.2
ENV FIXREVIEW_SLITHER=/opt/slither-venv/bin/slither

COPY fixreview /opt/fixreview/fixreview
COPY tests /opt/fixreview/tests
COPY docker/entrypoint.sh /usr/local/bin/fixreview
RUN chmod 755 /usr/local/bin/fixreview

# Non-root user. Clones and workspaces live in named volumes by default.
RUN useradd -m -u 1000 fixreview && mkdir -p /clones /ws /work && chown fixreview /clones /ws /work
USER fixreview
RUN git config --global core.longpaths true && git config --global advice.detachedHead false \
    && git config --global --add safe.directory '*'
# FFI: fixreview turns ffi off itself (in its workspace copy of foundry.toml) unless a manifest sets allow_ffi = true.
# FOUNDRY_FFI is not set here: Forge ignores that variable, so it would not turn ffi off.
ENV PATH=/opt/foundry/bin:$PATH FIXREVIEW_CLONES=/clones FIXREVIEW_WS=/ws
WORKDIR /work
ENTRYPOINT ["fixreview"]
CMD ["help"]
