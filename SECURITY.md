# Security Policy

## Supported Versions

Security fixes are actively maintained on the `main` branch and the latest `1.x` release.

## Security & Privacy Architecture Highlights

- **Password Storage:** Salted `bcrypt` (12 rounds).
- **Session Tokens:** HMAC-SHA256 JWT signed with an environment-supplied `SECRET_KEY`.
- **SQL Injection Prevention:** All database operations use SQLAlchemy 2.x ORM parameterized queries.
- **Rate Limiting & Abuse Prevention:** Sliding-window rate limiting on global API endpoints and stricter hourly limits on spam report submissions, plus 24-hour duplicate detection.
- **Upload Validation:** Allowlisted MIME types (PNG, JPEG, WEBP, PDF, UTF-8 TXT), magic-byte signature verification, 5 MB cap, and randomized UUID filenames.
- **Privacy Isolation:** Private personal call logs are strictly scoped to the authenticated user and never exposed on public endpoints. Public reports are screened to block sensitive PII patterns.

## Reporting a Vulnerability

Please **do not** open a public GitHub issue for security vulnerabilities, authentication bypasses, or PII exposure bugs.

Instead, report vulnerabilities privately via GitHub Security Advisories (**Security -> Advisories -> Report a vulnerability**) on this repository. Include:
1. A clear description of the vulnerability and affected endpoints/files.
2. Minimal reproduction steps or proof-of-concept.
3. Suggested mitigation if known.

We aim to acknowledge reports within 72 hours and coordinate a fix before public disclosure.
