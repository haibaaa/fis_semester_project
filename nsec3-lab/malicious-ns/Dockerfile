FROM debian:bookworm-slim

RUN apt-get update && apt-get install -y \
    nsd \
    ldnsutils \
    dnsutils \
    openssl \
    && rm -rf /var/lib/apt/lists/*

RUN mkdir -p /etc/nsd /var/db/nsd

COPY nsd.conf /etc/nsd/nsd.conf
COPY attack.er.zone /etc/nsd/attack.er.zone
COPY sign_zone.sh /sign_zone.sh
RUN chmod +x /sign_zone.sh

# Sign zone and start NSD
CMD ["/bin/bash", "-c", "/sign_zone.sh && nsd -d -c /etc/nsd/nsd.conf"]
