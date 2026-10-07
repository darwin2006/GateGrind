FROM debian:bookworm-slim

# Install Icarus Verilog and minimal runtime dependencies
RUN apt-get update && \
    apt-get install -y --no-install-recommends iverilog ca-certificates && \
    rm -rf /var/lib/apt/lists/*

# Create a non-root user and workspace directories
RUN useradd -m -u 1000 -s /bin/bash sandboxuser && \
    mkdir -p /work /src && \
    chown -R sandboxuser:sandboxuser /work /src

USER sandboxuser
WORKDIR /work
