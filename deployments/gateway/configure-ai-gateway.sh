#!/bin/sh
set -eu

AI_GATEWAY_ORIGIN=${AI_SERVICE_GATEWAY_URL:-}
AI_GATEWAY_ENABLED=1
if [ -z "$AI_GATEWAY_ORIGIN" ]; then
    AI_GATEWAY_ORIGIN=http://127.0.0.1:9
    AI_GATEWAY_ENABLED=0
elif ! printf '%s\n' "$AI_GATEWAY_ORIGIN" | grep -Eq '^https?://([a-zA-Z0-9]([a-zA-Z0-9.-]*[a-zA-Z0-9])?|\[[a-fA-F0-9:]+\])(:[0-9]{1,5})?$'; then
    echo 'AI_SERVICE_GATEWAY_URL must be an http(s) origin without credentials, path, query, or fragment' >&2
    exit 1
fi
KOCHWIKI_FRONTEND_ORIGIN=http://frontend:80
if [ "${KOCHWIKI_FRONTEND_DEV_SERVER:-0}" = 1 ]; then
    KOCHWIKI_FRONTEND_ORIGIN=http://host.docker.internal:4200
fi

KOCHWIKI_ABSOLUTE_REDIRECT=on
KOCHWIKI_HTTP_LISTEN='listen 80;
    listen [::]:80;'
TLS_TERMINATING_PROXY_ENABLED=${TLS_TERMINATING_PROXY_ENABLED:-0}
if [ "$TLS_TERMINATING_PROXY_ENABLED" = 1 ]; then
    KOCHWIKI_ABSOLUTE_REDIRECT=off
    KOCHWIKI_HTTP_LISTEN='listen kochwiki-gateway:80;'
else
    TLS_TERMINATING_PROXY_ENABLED=0
fi

export AI_GATEWAY_ORIGIN AI_GATEWAY_ENABLED KOCHWIKI_FRONTEND_ORIGIN KOCHWIKI_ABSOLUTE_REDIRECT KOCHWIKI_HTTP_LISTEN TLS_TERMINATING_PROXY_ENABLED
envsubst '${AI_GATEWAY_ORIGIN} ${AI_GATEWAY_ENABLED} ${KOCHWIKI_FRONTEND_ORIGIN} ${KOCHWIKI_ABSOLUTE_REDIRECT} ${KOCHWIKI_HTTP_LISTEN} ${TLS_TERMINATING_PROXY_ENABLED}' < /etc/nginx/kochwiki-gateway.conf.template > /etc/nginx/conf.d/default.conf

if [ "$TLS_TERMINATING_PROXY_ENABLED" = 1 ]; then
    certificate=/usr/local/share/ca-certificates/certificate-gateway.crt
    if [ -e "$certificate" ]; then
        openssl x509 -in "$certificate" -noout
        update-ca-certificates
    fi

    private_ip=$(getent ahostsv4 kochwiki-private-gateway | awk 'NR == 1 {print $1}')
    case "${GATEWAY_HTTPS_PORT:-4433}" in
        *[!0-9]*|'') echo 'GATEWAY_HTTPS_PORT must be numeric' >&2; exit 1 ;;
    esac
    test -n "$private_ip"
    cat >> /etc/nginx/conf.d/default.conf <<EOF
server {
    listen ${private_ip}:80;
    set \$ai_gateway "${AI_GATEWAY_ORIGIN}";
    set \$ai_enabled ${AI_GATEWAY_ENABLED};
    resolver 127.0.0.11 valid=10s ipv6=off;
    location = /api/v1/embeddings {
        if (\$ai_enabled = 0) { return 503; }
        proxy_pass \$ai_gateway/api/v1/embeddings;
        proxy_ssl_server_name on;
        proxy_ssl_verify on;
        proxy_ssl_trusted_certificate /etc/ssl/certs/ca-certificates.crt;
    }
}
EOF
    cat >> /etc/nginx/nginx.conf <<EOF
stream {
    resolver 127.0.0.11 valid=10s ipv6=off;
    server {
        listen ${private_ip}:${GATEWAY_HTTPS_PORT:-4433};
        set \$certificate_gateway certificate-gateway;
        proxy_pass \$certificate_gateway:${GATEWAY_HTTPS_PORT:-4433};
    }
}
EOF
fi
