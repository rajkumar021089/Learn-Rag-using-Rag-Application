# Secure AI-Assisted Coding

## Purpose
Use AI coding tools without security, reliability or ownership breaches.

## Rules
- Human owns every line; understand, review and test before deployment.
- No direct deployment of unverified AI-generated code.
- No secrets in code, Git, chat, screenshots or logs. Use environment variables and secret storage.
- Validate inputs, enforce authentication/authorisation where applicable, least privilege for API keys.
- Pin dependencies, check licences/vulnerabilities, avoid unknown packages.
- Add tests for critical paths, error handling, logging without sensitive data, and rollback plan.
- Respect spending limits and rate limits; confirm before any paid action.
- Document architecture, decisions, risks and operating steps.

## Before Merge/Deploy
Tests pass, security review done, secrets scan clean, README updated, backup/rollback known, owner approval recorded.
