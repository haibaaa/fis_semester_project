FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        dnsutils \
        iputils-ping \
        ldnsutils \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /workspace

COPY ldns-zwalk /usr/local/bin/ldns-zwalk

RUN chmod 0755 /usr/local/bin/ldns-zwalk

CMD ["sleep", "infinity"]
