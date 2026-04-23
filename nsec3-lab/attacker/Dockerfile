FROM kalilinux/kali-rolling:latest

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

CMD ["/bin/bash"]
