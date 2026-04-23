FROM debian:bookworm-slim

ENV DEBIAN_FRONTEND=noninteractive

RUN apt-get update \
    && apt-get install -y --no-install-recommends \
        bind9-utils \
        dnsutils \
        nsd \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /opt/lab

COPY nsd.conf /etc/nsd/nsd.conf
COPY attack.er.zone /opt/lab/attack.er.zone
COPY sign_zone.sh /opt/lab/sign_zone.sh

RUN chmod 0755 /opt/lab/sign_zone.sh \
    && mkdir -p /etc/nsd/zones /etc/nsd/keys /var/run/nsd

CMD ["/bin/bash", "-lc", "/opt/lab/sign_zone.sh && exec nsd -d -c /etc/nsd/nsd.conf"]
