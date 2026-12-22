# Docker Guard · Mobile Control · Nano Node Agent

Two-part mobile-friendly architecture for protecting browser apps, AI assistants, and CLIs, plus a lightweight Nano node agent with online/offline queueing.

**License:** [CC BY-NC-ND 4.0](LICENSE)  
**Notice / Terms:** [NOTICE](NOTICE)  
**Security:** [SECURITY.md](SECURITY.md)

> You cannot natively run the full Docker Engine daemon inside a stock iPhone (iOS sandboxing blocks it), and running Docker natively on Android usually requires root, custom kernel support, or a VM/container workaround. This project uses a host-side guard + remote CLI + mobile agent model.

## 1. Docker Guard Container

Isolated egress/policy guard so AI CLIs and browser automation cannot freely exfiltrate tokens or hit arbitrary hosts.

```bash
docker compose up -d --build
docker compose exec cli-sandbox sh
# Blocked domains fail; allowlisted API endpoints respond.
```

Hardening applied:

- `read_only: true`
- `cap_drop: ["ALL"]`
- `security_opt: ["no-new-privileges:true"]`
- Non-root user `65534:65534`
- Allowlist-only tinyproxy (`FilterDefaultDeny Yes`)

Default allowlist (edit in `guard-entrypoint.sh`):

- `api.anthropic.com`
- `api.openai.com`
- `*.nano.org`

## 2. Local Docker CLI Wrapper (`mdocker`)

Phones rarely run `dockerd`. Use a Docker context over SSH (ideally Tailscale/WireGuard).

**Host (once):**

```bash
docker context create mobile-host --docker "host=ssh://user@YOUR_HOST_TAILSCALE_IP"
```

**Phone (Termux / Blink / Termius):**

```bash
chmod +x mdocker
./mdocker guard-status
./mdocker exec-safe cli-sandbox sh
```

## 3. Nano Node Agent

Stdlib-only Python agent:

- **Online:** polls/submits to a Nano node RPC and flushes the queue.
- **Offline:** persists intents in SQLite and waits for connectivity.

```bash
# Offline queue
NANO_OFFLINE=1 python3 nano_agent.py queue-account nano_1...
python3 nano_agent.py status

# Online flush (point at your node or SSH-forwarded 7076)
NANO_RPC_URL=http://127.0.0.1:7076 python3 nano_agent.py sync
```

## 4. PQC / Elliptic-curve attestation (`pqc_crypto.py`)

Optional payload sealing for manifests and agent artifacts:

- **ML-KEM-768** (FIPS 203) via `liboqs-python` when installed; otherwise SHA-256 digest fallback.
- **X25519** (elliptic curve) via `cryptography` when installed; otherwise stdlib HMAC fallback.

```bash
python3 pqc_crypto.py some-file.bin
# or: echo -n "payload" | python3 pqc_crypto.py
```

Does **not** replace wallet signing. See SECURITY.md.

## Key & Wallet Isolation (required)

**Never** pass private keys or seed phrases through an AI CLI sandbox or HTTP proxy container. Keep signing isolated on a dedicated offline/hardware-backed step. Treat `guard-proxy` as defense-in-depth only.

## Attribution

Copyright (c) 2026 j-mosij.  
Forks and redistribution must retain attribution under CC BY-NC-ND 4.0. See [NOTICE](NOTICE).
