#!/usr/bin/env bash
set -euo pipefail

mkdir -p /tmp/tinyproxy
cat <<'EOF' > /etc/tinyproxy/allowlist.txt
^https?://api\.anthropic\.com(/|$)
^https?://api\.openai\.com(/|$)
^https?://([a-z0-9-]+\.)*nano\.org(/|$)
EOF

exec tinyproxy -d -c /etc/tinyproxy/tinyproxy.conf
