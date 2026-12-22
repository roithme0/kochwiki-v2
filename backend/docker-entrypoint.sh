#!/bin/sh
set -eu

certificate=/usr/local/share/ca-certificates/certificate-gateway.crt
if [ -e "$certificate" ]; then
    openssl x509 -in "$certificate" -noout
    update-ca-certificates
fi

exec "$@"
