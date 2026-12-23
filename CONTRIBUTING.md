# Contributing to CallShield India

Thank you for helping improve CallShield India! This project is committed to defensive, privacy-preserving, lawful anti-spam tooling for Indian telecom users.

## Scope & Ethical Guardrails

All contributions must uphold our core defensive principles:
- **Allowed:** Phone number normalization, explainable pattern analysis, privacy enhancements, accessibility, PWA improvements, TRAI/operator UCC documentation templates, localization, and test coverage.
- **Strictly Prohibited:** Any code enabling automated calling, SMS/call flooding, harassment, retaliation, unauthorized telecom access, scraping personal data, or publishing PII of alleged callers.

## Development Workflow

1. Fork the repository and create a descriptive feature branch (`git checkout -b feat/your-feature`).
2. Follow existing code style:
   - Backend: Python 3.11+ type annotations, Pydantic v2 schemas, SQLAlchemy 2.x parameterized queries (never raw string-interpolated SQL).
   - Frontend: Strict TypeScript, accessible Tailwind CSS components, mobile/iPad-first responsiveness.
3. Add or update unit/integration tests for every change:
   - Backend: `cd backend && PYTHONPATH=. pytest -v`
   - Frontend: `cd frontend && npm test && npm run build`
4. Keep commit messages clear and concise. Never commit `.env` files, secrets, or real individuals' phone numbers/PII.
5. Open a Pull Request describing the problem solved, tests run, and any privacy/security considerations.
