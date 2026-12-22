# Security Policy

## Supported Versions

Only the latest commit on `main` is considered current.

## Reporting a Vulnerability

Do **not** open public issues for security-sensitive findings.

Report privately via GitHub Security Advisories (preferred) or by contacting the repository owner directly.

Include description, reproduction steps, impact, and any suggested fix.

## Scope & Hardening

This project provides:

1. **Docker Guard Container** — allowlist-only egress proxy (tinyproxy) run as non-root (`65534`), read-only rootfs, all capabilities dropped, `no-new-privileges`.
2. **CLI sandbox** — same hardening; forced through the guard proxy via `HTTP(S)_PROXY`.
3. **Mobile Docker CLI wrapper (`mdocker`)** — remote Docker context over SSH (preferably Tailscale/WireGuard). No local dockerd credentials stored on the phone by design.
4. **Nano Node Agent** — offline queue + online RPC sync. **Does not handle private keys or seeds.**
5. **pqc_crypto.py** — optional ML-KEM-768 + X25519 attestation helpers with clean fallbacks. Not a wallet signer.

### Explicit non-goals / warnings

- The guard proxy is **not** a substitute for proper key isolation. TLS inspection and domain allowlists can be bypassed by pinned or custom transports.
- Never inject wallet seeds, private keys, or signing material into the sandbox, proxy, or agent database.
- Keep signing on a dedicated offline or hardware-backed step.

### Deployment recommendations

- Prefer internal/VPN-only Docker host access (Tailscale/WireGuard).
- Do not expose Docker TCP without mutual TLS and strong auth.
- Review and tighten the allowlist in `guard-entrypoint.sh` for your threat model.
- Run `docker compose` with the provided `read_only`, `cap_drop`, and `security_opt` settings.
