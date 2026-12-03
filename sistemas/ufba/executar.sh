#!/bin/sh
set -eu
cd "$(dirname "$0")/../.."
image=elasticsearch@sha256:29f6b68a0088238f4a108e6c725163130e382a0f34ed62159c82e3961f0639fa
container=$(docker run --platform linux/amd64 --rm -d -p 127.0.0.1::9200 \
    -e 'ES_JAVA_OPTS=-Xms256m -Xmx256m' "$image" elasticsearch \
    -Etransport.host=127.0.0.1 -Ehttp.host=0.0.0.0)
trap 'docker stop "$container" >/dev/null 2>&1 || true' EXIT
trap 'exit 1' INT TERM
addr=$(docker port "$container" 9200/tcp)
CDC_ES_PORT=${addr##*:}
export CDC_ES_PORT
tries=0
until curl -fsS --max-time 2 "http://127.0.0.1:$CDC_ES_PORT/" >/dev/null 2>&1; do
    tries=$((tries + 1))
    if [ "$tries" -ge 60 ]; then docker logs "$container"; exit 1; fi
    sleep 1
done
python3 -m sistemas.reconstruir elasticsearch
