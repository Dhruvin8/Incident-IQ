# Security Policy

## Project status

IncidentIQ is an engineering prototype intended for local development, testing, and demonstrations.

The current project does **not** provide application-level user authentication or role-based authorization. Do not expose the API or dashboard to the public internet, use it for sensitive operational data, or connect it to production infrastructure.

The remediation workflow records proposed actions and workflow state. It does not execute production changes. The `approved_by` value in the current prototype must not be treated as verified identity or proof of authorization.

## Supported versions

Security fixes are currently considered for the latest version on the `main` branch.

## Reporting a vulnerability

Please do not report security vulnerabilities in public GitHub issues.

Use GitHub's private vulnerability reporting feature for this repository if it is enabled. If private reporting is unavailable, contact the repository owner privately through GitHub before sharing technical details publicly.

When reporting, include:
- A concise description of the issue.
- The affected file, endpoint, or component.
- Reproduction steps that do not expose real secrets or personal data.
- The potential impact and any suggested mitigation.

Do not include live credentials, customer information, private logs, or production data in a report.

## Security expectations for contributors

- Never commit `.env` files, credentials, access tokens, private keys, customer data, or production logs.
- Use synthetic data in tests and demonstrations.
- Treat logs, runbooks, retrieved documents, and model output as untrusted input.
- Do not grant an LLM unrestricted shell, SQL, or infrastructure access.
- Review operational recommendations before carrying them out.
