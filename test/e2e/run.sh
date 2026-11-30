#!/bin/bash
# Usage: run.sh <sp-image> <result-dir>
# Logs in through a disposable Shibboleth IdP to a page protected by <sp-image> and checks the released attributes.
set -euo pipefail

SP_IMAGE="$1"
RESULT="$(realpath -m "$2")"
HERE="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PYTHON="${PYTHON:-python3}"
WORK="$(mktemp -d)"

cleanup() {
    docker logs e2e-sp > "${RESULT}/sp.log" 2>&1 || true
    docker logs e2e-idp > "${RESULT}/idp.log" 2>&1 || true
    docker rm -f e2e-sp e2e-idp > /dev/null 2>&1 || true
    # The IdP container writes its certificate into the exchange directory as root.
    docker run --rm -v "${WORK}:/work" busybox rm -rf /work/exchange
    rm -rf "${WORK}"
}
trap cleanup EXIT

wait_for() {
    local name="$1"; shift
    for _ in $(seq 120); do
        if "$@" > /dev/null; then
            return 0
        fi
        sleep 5
    done
    echo "${name} did not become ready" >&2
    return 1
}

mkdir -p "${RESULT}"
docker build -t e2e-idp "${HERE}/idp"

exchange="${WORK}/exchange"
mkdir -p "${exchange}"
openssl req -x509 -newkey rsa:3072 -nodes -days 2 -subj '/CN=E2E SP' \
    -keyout "${exchange}/sp-key.pem" -out "${exchange}/sp-cert.pem"
# shibd drops privileges to the shibd user, while the exchange directory is mounted read-only.
chmod 644 "${exchange}/sp-key.pem"
"${PYTHON}" -I "${HERE}/metadata.py" sp "${exchange}/sp-cert.pem" "${exchange}/sp-metadata.xml"

docker run -d --name e2e-idp -p 18089:8080 -v "${exchange}:/exchange" e2e-idp
wait_for IdP docker exec e2e-idp curl -fsS http://localhost:8080/idp/status
"${PYTHON}" -I "${HERE}/metadata.py" idp "${exchange}/idp-signing.crt" "${exchange}/idp-metadata.xml"

docker run -d --name e2e-sp -p 18088:80 \
    -v "${exchange}:/exchange:ro" \
    -v "${HERE}/sp/shibboleth2.xml:/etc/shibboleth/shibboleth2.xml:ro" \
    -v "${HERE}/sp/attribute-map.xml:/etc/shibboleth/attribute-map.xml:ro" \
    -v "${HERE}/sp/e2e.conf:/etc/httpd/conf.d/e2e.conf:ro" \
    -v "${HERE}/sp/attrs:/var/www/cgi-bin/attrs:ro" \
    "${SP_IMAGE}"
wait_for SP docker exec e2e-sp curl -fsS -o /dev/null http://localhost/Shibboleth.sso/Status
docker exec e2e-sp rpm -qf /usr/sbin/shibd /usr/sbin/httpd | tee "${RESULT}/packages.txt"

"${PYTHON}" -I "${HERE}/login.py" "${RESULT}"
