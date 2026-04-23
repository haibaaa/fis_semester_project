FROM debian:bookworm-slim

RUN apt-get update && apt-get install -y \
    unbound \
    dnsutils \
    procps \
    && rm -rf /var/lib/apt/lists/*

COPY unbound.conf /etc/unbound/unbound.conf

# Expose DNS port
EXPOSE 53/udp
EXPOSE 53/tcp

CMD ["unbound", "-d", "-c", "/etc/unbound/unbound.conf"]
