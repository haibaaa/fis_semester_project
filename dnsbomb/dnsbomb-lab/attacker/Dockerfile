# attacker/Dockerfile
FROM kalilinux/kali-rolling

RUN apt-get update && apt-get install -y \
    python3 \
    python3-pip \
    python3-scapy \
    tcpdump \
    iputils-ping \
    dnsutils \
    net-tools \
    iproute2 \
    --no-install-recommends \
    && pip3 install dnspython --break-system-packages \
    && rm -rf /var/lib/apt/lists/*

COPY dnsbomb.py /usr/local/bin/dnsbomb.py
RUN chmod +x /usr/local/bin/dnsbomb.py

CMD ["tail", "-f", "/dev/null"]
