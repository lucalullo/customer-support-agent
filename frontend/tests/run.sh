#!/bin/sh
set -eu
# TLS fixture for WebKit. Trust exists exclusively in the disposable browser image.
if [ "$1" = webkit ]; then
  openssl req -x509 -newkey rsa:2048 -nodes -days 1 -subj /CN=localhost \
    -addext "subjectAltName=DNS:localhost" -keyout /tmp/localhost.key -out /tmp/localhost.crt 2>/dev/null
  install -m 644 /tmp/localhost.crt /usr/local/share/ca-certificates/support-local.crt
  update-ca-certificates >/dev/null 2>&1
  export NODE_EXTRA_CA_CERTS=/tmp/localhost.crt
  chmod 644 /tmp/localhost.crt
  chown pwuser /tmp/localhost.key
  export SUPPORT_TEST_URL=https://localhost:8080
fi
exec runuser -u pwuser -- node tests/loopback.mjs "$1"
