# AGENTS.md — VitaChain STAT Courier (Zero-Trust Multi-Agent Procurement)

This repository implements a **Zero-Trust Delegated Multi-Agent Organ & Blood-Product Courier Dispatch** system in **6 vertical slices**.

## Architecture & Zero-Trust Rules
1. **Never put authorization policy in LLM prompts.** System prompts are advisory; all budget caps, scope checks, and AuthZEN rules must be enforced deterministically in `agentgateway` or ADK Python callbacks.
2. **Scoped delegation only.** Never forward raw human/clinician credentials to external vendor agents or MCP servers. Use ThunderID **RFC 8693 Token Exchange** + **RFC 8707 Audience Restriction**.
3. **Pin dependencies.** Lock working SDK versions in `pyproject.toml` / `requirements.txt` as each phase stabilizes.

## Git & GitHub Workflow (Mandatory)
- **Branch per feature:** Always create a new branch against `main` (e.g. `feat/phase-1-baseline-adk`, `feat/phase-2-mcp-server`). Never commit feature work directly to `main`.
- **Commit frequently:** Keep commits small, focused, and descriptive.
- **Issues & PRs:** Every feature/phase must have a corresponding GitHub Issue and Pull Request using the templates in `.github/`.
- **Secrets:** Never commit `.env` files or API keys. Commit `.env.example` only.

## Repository Layout
- `coordinator-agent/` — Hospital Coordinator Agent (Google ADK)
- `vendor-agent/` — VitaChain Courier Agent (A2A server)
- `mcp-inventory/` — Blood-Bank & Courier Dispatch MCP Server (Streamable HTTP)
- `policy-infra/` — ThunderID, `agentgateway`, Agent Router, OpenTelemetry
- `skills/` — Reusable `SKILL.md` Agent Skills
- `tests/` — Negative security tests (token replay & prompt injection)
