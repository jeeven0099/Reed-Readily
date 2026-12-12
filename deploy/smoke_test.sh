#!/usr/bin/env bash
# Start the built image and check that the app works before it is deployed. Free: no API key,
# no passcode, no model calls. Usage: deploy/smoke_test.sh <image>
set -euo pipefail
IMAGE="${1:-readily}"
URL=http://localhost:7860

docker run -d --name readily-smoke -p 7860:7860 "$IMAGE" >/dev/null
trap 'docker logs readily-smoke 2>&1 | tail -40; docker rm -f readily-smoke >/dev/null' EXIT

echo "waiting for the server"
for _ in $(seq 60); do curl -sf "$URL/" >/dev/null && break; sleep 2; done
curl -sf "$URL/" | grep -q "<title>" || { echo "FAIL: the page did not load"; exit 1; }
echo "ok   page"
# The page and its script must be re-checked on every load, or a deploy can pair an old page with a new script.
curl -sI "$URL/static/app.js" | grep -qi "^cache-control: no-cache" || { echo "FAIL: app.js is not sent with Cache-Control: no-cache"; exit 1; }
echo "ok   page and scripts re-checked on every load"

for path in /api/guides /api/questionnaires /api/policies /api/journal /static/app.js; do
  code=$(curl -s -o /dev/null -w "%{http_code}" "$URL$path")
  [ "$code" = 200 ] || { echo "FAIL: $path returned $code"; exit 1; }
  echo "ok   $path"
done

# Saving to a private dataset is off here (READILY_SYNC_REPO is not set), and the health check says so.
curl -sf "$URL/api/health" | grep -q '"state":"off"' || { echo "FAIL: /api/health"; exit 1; }
echo "ok   /api/health (saving off)"

# No passcode is set in this container, so paid and saving actions must be refused.
code=$(curl -s -o /dev/null -w "%{http_code}" -X POST "$URL/api/unlock" \
       -H "content-type: application/json" -d '{"passcode": "guess"}')
[ "$code" = 403 ] || { echo "FAIL: unlock without a server passcode returned $code, expected 403"; exit 1; }
echo "ok   paid actions locked without a passcode"

# Search: the baked-in model and the committed index must load on Linux and find the right policy.
# HF_ENDPOINT points nowhere, so this only passes if the model loads from the image, not the network.
docker exec -i -e HF_ENDPOINT=http://127.0.0.1:9 readily-smoke python - <<'EOF'
import sys
sys.path.insert(0, "readily")
from search import Searcher
s = Searcher("data/app/library/index", "data/app/library/policies")
ids = [r["id"] for r in s.search("notify CalOptima when a Member elects hospice", 5)]
print("     top results:", ids[:3])
assert ids and ids[0].startswith("GG.1503"), ids
print("ok   search")
EOF
