# Security Policy

## Reporting a Vulnerability

If you find a security issue in Mail Handler, please **do not open a public GitHub issue**.

Instead, email **jonglst.tech@gmail.com** with:

- A description of the issue and its impact
- Steps to reproduce (URLs, payloads, expected vs actual behavior)
- Any suggested fix

You should receive an acknowledgement within 72 hours. Once a fix is in place, the disclosure will be credited (unless you prefer to remain anonymous).

## Scope

In scope:

- The deployed API service (Render-hosted; URL shared on request)
- The web client at the project's Vercel URL
- The source code in this repository

Out of scope:

- Vulnerabilities in third-party services (Google OAuth, Render, Vercel, Neon Postgres) — please report those upstream.
- Denial-of-service via traffic flooding.
- Self-XSS or social engineering against the maintainer.

## Supported Versions

Only the latest commit on `main` receives security fixes. There are no backported patches for older revisions.

## Security Posture

The codebase implements the following defenses:

- OAuth refresh tokens are encrypted at rest with `APP_ENCRYPTION_KEY`.
- All `/emails`, `/runs`, `/drafts`, `/settings` routes require an authenticated user (`Depends(get_current_user)`).
- The image proxy (`/img-proxy`) accepts only HMAC-signed URLs and resolves the target hostname against an SSRF blocklist (RFC1918, loopback, link-local, IPv6 ULA/link-local).
- HTML email bodies are sanitized (see `api/services/sanitize.py`) and rendered in a sandboxed iframe.
- CI runs `gitleaks`, `pip-audit`, `npm audit`, and `CodeQL` on every PR (see `.github/workflows/`).
- Dependencies are updated weekly via Dependabot.

See [`.github/DEPLOYMENT.md`](.github/DEPLOYMENT.md) for the operational runbook (secret rotation, rollback, branch protection).
