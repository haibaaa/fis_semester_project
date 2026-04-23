FROM debian:bookworm-slim

RUN apt-get update && apt-get install -y \
    dnsutils \
    bind9-dnsutils \
    python3 \
    python3-pip \
    bash \
    procps \
    htop \
    && rm -rf /var/lib/apt/lists/*

# Install dnspython for the Python attack script
RUN pip3 install dnspython --break-system-packages

WORKDIR /attack

COPY attack.py /attack/attack.py

CMD ["/bin/bash"]
