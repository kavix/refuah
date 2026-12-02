# Implementation Plan: Zero-Trust Delegated Multi-Agent Organ & Blood-Product Courier Dispatch ("VitaChain STAT Courier")

## Goal Description

Build a **Zero-Trust Delegated Multi-Agent Procurement & Supply Chain Broker** in six incremental vertical slices, grounded in a high-stakes medical scenario: **Organ & Blood-Product Courier Dispatch ("VitaChain STAT Courier")**.

### Real-World Problem & Scenario
During emergency surgeries or trauma cases, a hospital **Triage / Blood-Bank Coordinator** must rapidly locate compatible blood products (e.g., `O-NEG-RBC-UNIT`, `AB-PLASMA-CRYO`, `HLA-MATCHED-PLATELETS`) or time-critical organ transport slots from an external **Regional Blood Bank & Medical Courier** (**VitaChain Logistics**).
- **Why Identity & Zero-Trust Are Critical:**
  1. **Chain-of-Custody & HIPAA Minimization:** Only an authenticated, on-duty **Hospital Clinician / Blood-Bank Officer** can authorize a STAT dispatch. The external courier agent must *never* receive the clinician's full hospital/EHR credentials or raw patient identifiers.
  2. **Scoped Delegation:** The Hospital Coordinator Agent uses **OAuth 2.1 Token Exchange (RFC 8693)** and **Audience Restriction (RFC 8707)** to mint a short-lived, down-scoped token (`dispatch:quote`, bound strictly to `vitachain-mcp`).
  3. **Autonomous vs. Step-Up Threshold:** Routine blood-product restocks under **$2,500** auto-approve; any STAT courier dispatch **>$2,500** or flagged as **Critical Organ / Rare-Type** triggers **CIBA / Step-Up Approval** from the Attending Physician/Officer.
  4. **Prompt Injection & Token Replay Defense:** A tampered supplier catalog entry (e.g., a poisoned blood-product description) cannot trick the agent into bypassing budget/authorization checks, and an `inventory:read` token cannot be replayed to invoke `create_quote` / `dispatch_courier`.

```mermaid
sequenceDiagram
    autonumber
    actor Clinician as On-Duty Clinician (ThunderID)
    participant Coord as Hospital Coordinator Agent (ADK)
    participant IdP as ThunderID (RFC 8693 / 8707 / CIBA)
    participant Vendor as VitaChain Courier Agent (A2A)
    participant GW as agentgateway (AuthZEN PDP/PEP)
    participant MCP as MCP Blood-Bank & Dispatch Server

    Clinician->>Coord: "STAT request: 4x O-NEG-RBC-UNIT (max budget $2,200)"
    Coord->>IdP: Exchange clinician token -> down-scoped token (aud: vitachain-mcp, scope: quotes:request)
    IdP-->>Coord: Scoped JWT
    Coord->>Vendor: A2A Task (Agent Card verified + Scoped JWT)
    Vendor->>GW: MCP Streamable HTTP (check_stock / create_quote + JWT)
    GW->>GW: Validate JWT, Audience, Scopes, AuthZEN Policy
    alt Dispatch <= $2,500 & Non-Critical
        GW->>MCP: Forward tool call
        MCP-->>GW: Compatibility, Cold-Chain ETA & Quote
    else Dispatch > $2,500 or Critical Organ
        GW-->>Coord: Step-Up Approval Required
        Coord->>IdP: Trigger CIBA / Attending Physician Approval
        Clinician-->>IdP: Approve
        IdP-->>Coord: Elevated Token
    end
```

---

## Repository Structure

```text
procurement-agent-zero-trust/
├── AGENTS.md                          # Repo-wide rules for coding agents (zero-trust & phase boundaries)
├── README.md
├── demo.sh                            # Single startup & demo script (Phase 6)
├── skills/
│   └── cold-chain-triage/
│       └── SKILL.md                   # Reusable Agent Skill: blood-type & cold-chain SOP
├── coordinator-agent/                 # Hospital Coordinator Agent (Google ADK)
│   ├── .env                           # GOOGLE_GENAI_USE_VERTEXAI=FALSE, GOOGLE_API_KEY
│   ├── pyproject.toml
│   └── coordinator_agent/
│       ├── __init__.py
│       └── agent.py                   # ADK agent + deterministic budget/guardrail callbacks
├── vendor-agent/                      # VitaChain Courier Agent (A2A server)
│   ├── pyproject.toml
│   └── server.py                      # A2A service + /.well-known/agent.json Agent Card
├── mcp-inventory/                     # Blood-Bank & Courier Dispatch MCP Server
│   ├── pyproject.toml
│   └── server.py                      # FastMCP Streamable HTTP (check_stock, create_quote)
├── policy-infra/                      # Zero-Trust Gateway, IdP & Observability
│   ├── docker-compose.yml             # ThunderID, agentgateway, Agent Router, Jaeger/OTel
│   ├── agent-router/
│   │   └── config.yaml                # Envoy-based Agent Router (Open Responses LLM routing)
│   ├── agentgateway/
│   │   └── policy.yaml                # JWT validation, RFC 8707 audience, AuthZEN rules
│   └── thunderid/
│       └── clients.json               # Registered clients (Clinician, Coordinator, Vendor, MCP)
└── tests/
    └── test_security.py               # Negative tests: token replay & prompt injection
```

---

## User Review Required

> [!IMPORTANT]
> **Workspace & Tech Stack Confirmation:**
> - All code will live under `/Users/kavix/procurement-agent-zero-trust/` with 4 subdirectories: `mcp-inventory/`, `coordinator-agent/`, `vendor-agent/`, and `policy-infra/`.
> - Python 3.10+ will be used for ADK, MCP, and A2A services, with `pyproject.toml` / `requirements.txt` pinning versions as each slice stabilizes.
> - **ThunderID** and **agentgateway** will run in containers via `docker compose` in Phase 5–6.

---

## Open Questions

> [!WARNING]
> Please confirm or clarify the following before we begin Phase 1:
> 1. **Gemini API Key:** Do you have a `GOOGLE_API_KEY` from Google AI Studio ready to place in `.env` for Phase 1?
> 2. **Container Runtime:** Do you have Docker / Docker Compose available locally for Phase 5 (`ThunderID`, `agentgateway`) and Phase 6 (`OpenTelemetry` / Jaeger)?
> 3. **Step-Up Approval Mode (Phase 5):** Do you prefer a simulated **CIBA** polling endpoint in ThunderID/mock-IdP, or an interactive CLI/ADK human-approval callback?

---

## Proposed Changes

### Phase 1: Local Dev Environment & Baseline ADK Agent
#### [NEW] `procurement-agent-zero-trust/coordinator-agent/`
- Initialize workspace directories: `mcp-inventory/`, `coordinator-agent/`, `vendor-agent/`, and `policy-infra/`.
- Set up Python virtual environment, install `google-adk`, and create `.env` (`GOOGLE_GENAI_USE_VERTEXAI=FALSE`, `GOOGLE_API_KEY=...`).
- Scaffold `coordinator_agent` (Hospital Blood-Bank & Courier Coordinator) with `adk create coordinator_agent` and verify local chat via `adk web`.

---

### Phase 2: MCP Blood-Bank Inventory & Courier Quote Server
#### [NEW] `procurement-agent-zero-trust/mcp-inventory/server.py`
- Implement FastMCP server with typed tools and docstrings:
  - `check_stock(item_id: str, qty: int) -> dict`: Returns available blood/organ transport units (e.g., `O-NEG-RBC-UNIT`, `AB-PLASMA-CRYO`, `ORGAN-CRYO-POD`), cold-chain temperature status, and unit cost (including a mock item with a prompt-injection payload in its description for Phase 6 testing).
  - `create_quote(item_id: str, qty: int, max_budget: float) -> dict`: Validates `unit_price * qty <= max_budget`, assigns a chain-of-custody tracking ID, and returns a structured dispatch quote.
- Expose over **Streamable HTTP** (`transport="streamable-http"`) on port `8001`.

---

### Phase 3: ADK + MCP & Deterministic Guardrails
#### [MODIFY] `procurement-agent-zero-trust/coordinator-agent/agent.py`
- Connect `coordinator_agent` to the MCP server's Streamable HTTP endpoint.
- Add deterministic ADK `before_tool_callback` / `after_tool_callback` guardrails:
  - Enforce autonomous spending cap (`$2,500`) and critical-item flag in Python code regardless of LLM output.
  - Strip/block any suspicious instructions returned in product descriptions.

---

### Phase 4: Agent2Agent (A2A) Hospital & Courier Agents
#### [NEW] `procurement-agent-zero-trust/vendor-agent/server.py`
- Stand up **VitaChain Courier Agent** as an A2A-compatible service with a discoverable `/.well-known/agent.json` **Agent Card** advertising `check_stock` and `request_dispatch_quote` skills.
#### [MODIFY] `procurement-agent-zero-trust/coordinator-agent/agent.py`
- Fetch and verify the VitaChain Agent Card, then delegate STAT quote requests over A2A multi-turn tasks.

---

### Phase 5: ThunderID, Token Exchange & `agentgateway`
#### [NEW] `procurement-agent-zero-trust/policy-infra/docker-compose.yml`
- Run **ThunderID** and **agentgateway** locally.
- Register clients: Clinician User, `coordinator-agent`, `vendor-agent`, and `mcp-inventory` resource server.
- Implement **RFC 8693 Token Exchange** + **RFC 8707 Audience Restriction** in `coordinator-agent` to obtain down-scoped tokens (`quotes:request`, `aud=vitachain-mcp`).
- Configure `agentgateway` in front of `mcp-inventory` to validate JWTs, enforce audience/scopes, and evaluate **AuthZEN** policy rules.
- Add CIBA / human step-up approval when `quote_total > 2500` or item is marked `CRITICAL_ORGAN`.

---

### Phase 6: OpenTelemetry, Negative Security Tests & Packaging
#### [NEW] `procurement-agent-zero-trust/tests/test_security.py`
- Instrument ADK, A2A, `agentgateway`, and MCP with **OpenTelemetry** traces (`Clinician -> Coordinator -> VitaChain Courier -> Gateway -> MCP`).
- Automated negative tests:
  1. **Audience/Scope Rejection:** Replay an `inventory:read` token against `create_quote` and assert `agentgateway` returns `403 Forbidden`.
  2. **Prompt Injection Containment:** Query the poisoned blood-product description and assert deterministic guardrails + `agentgateway` block unauthorized dispatch.
- Package with `docker compose` and a single `demo.sh` startup script.

---

### Phase 7: Cloud & Kubernetes Deployment (K8s / Helm + CI/CD)
#### [NEW] `refuah/k8s/` & `.github/workflows/ci.yml`
- Add `Dockerfile`s for `coordinator-agent`, `vendor-agent`, and `mcp-inventory`.
- Add Kubernetes manifests (Deployments, Services, Ingress/Gateway API) for `Agent Router`, `agentgateway`, `ThunderID`, `Jaeger/OTel`, and the Refuah agents/MCP server.
- Add GitHub Actions CI/CD workflow to run `pytest tests/test_security.py` and build container images on every PR.

---

## Verification Plan

### Automated Tests
- **Phase 2:** `uv run mcp dev mcp-inventory/server.py` (MCP Inspector).
- **Phase 3:** `adk run coordinator_agent` with test prompts under and over `$2,500`.
- **Phase 6:** `pytest tests/test_security.py` verifying both negative security tests pass.

### Manual Verification
- Inspect end-to-end OpenTelemetry trace in Jaeger/OTel viewer showing the full chain-of-custody delegation.
- Run `adk web` to demonstrate the interactive STAT dispatch flow.
