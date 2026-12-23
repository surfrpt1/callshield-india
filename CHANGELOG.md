# Changelog

All notable changes to CallShield India will be documented in this file.

The format is based on [Keep a Changelog](https://keepachangelog.com/en/1.1.0/), and this project adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).

## [1.0.0] - 2026-12-23

### Added
- **Backend (FastAPI + SQLAlchemy):**
  - Indian phone number normalization and TRAI series classification (`+91` mobile, STD landline, `140`, `1600`, `1601`, `1800`).
  - Explainable 5-factor rule-based Pattern Analysis & Confidence Scoring Engine with prefix-block cluster detection and dispute adjustments.
  - Spam report submission with 24-hour duplicate detection, anti-PII screening, rate limiting, and magic-byte validated evidence uploads.
  - Strictly isolated private Personal Call History API with manual entry, search, date filters, and CSV import/export.
  - TRAI & Telecom Operator (Jio, TRAI, Airtel, Vi, BSNL, Other) UCC Complaint Generator with 7-day actionable window assessment, Email drafts, Evidence Checklists, CSV, and ReportLab PDF exports.
  - Privacy-first optional authentication (`bcrypt` + JWT), JSON personal data export, and permanent account deletion.
  - Clearly labeled synthetic demonstration data seeder (`is_demo=true`).
  - `/health` database-checked health endpoint.
- **Frontend (React + TypeScript + Vite + Tailwind CSS PWA):**
  - Dark cybersecurity dashboard across all 9 main navigation sections.
  - Responsive mobile, tablet/iPad standalone safe-area, and desktop layouts.
  - Web App Manifest, PNG/SVG icons, Service Worker, offline fallback page, and client-side number normalization.
- **DevOps & Quality:**
  - 28 backend `pytest` unit/integration tests and 3 frontend `vitest` tests.
  - Dockerfiles, `docker-compose.yml`, Render Blueprint (`render.yaml`), and GitHub Actions CI workflow.
