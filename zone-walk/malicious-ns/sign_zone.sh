#!/usr/bin/env bash
set -euo pipefail

ZONE_NAME="attack.er"
ZONE_FILE="/opt/lab/attack.er.zone"
KEY_DIR="/etc/nsd/keys"
SIGNED_ZONE="/etc/nsd/zones/attack.er.signed"

mkdir -p "${KEY_DIR}" /etc/nsd/zones
cd "${KEY_DIR}"

rm -f K"${ZONE_NAME}".* || true

KSK_BASENAME="$(dnssec-keygen -a RSASHA256 -b 2048 -f KSK "${ZONE_NAME}")"
ZSK_BASENAME="$(dnssec-keygen -a RSASHA256 -b 1024 "${ZONE_NAME}")"

cp "${ZONE_FILE}" /tmp/attack.er.zone
for key_file in "${KEY_DIR}"/*.key; do
  cat "${key_file}" >> /tmp/attack.er.zone
done

dnssec-signzone \
  -o "${ZONE_NAME}" \
  -N increment \
  -f "${SIGNED_ZONE}" \
  /tmp/attack.er.zone \
  "${KEY_DIR}/${KSK_BASENAME}" \
  "${KEY_DIR}/${ZSK_BASENAME}"

dnssec-verify -o "${ZONE_NAME}" "${SIGNED_ZONE}"
echo "DNSSEC signing completed for ${ZONE_NAME}"
