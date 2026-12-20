# MCP & Agent Boundary Lab (`AgentGuard`)

<a href="https://github.com/alokyadav-pm/mcp-agent-boundary-lab/actions/workflows/mcp-gate.yml"><img src="https://github.com/alokyadav-pm/mcp-agent-boundary-lab/actions/workflows/mcp-gate.yml/badge.svg" alt="MCP Safety & A2A Contract Gate" /></a>

A reference architecture for **2027 enterprise agent safety**—combining **MCP context-budget hygiene**, an **A2A Agent Card (`agent_card/agent.json`)**, and a **3-tier irreversibility gate** that blocks destructive or unapproved actions even at `0.99` model confidence.

## 1. Problem & Target User
Connecting 40+ MCP tools to a single agent bloats context windows (~11,200 schema tokens per turn), degrades tool selection, and creates unacceptable blast-radius risk for GUI/computer-use and transactional agents.

## 2. 3-Tier Agent Safety Architecture
```mermaid
flowchart LR
    A["Agent / A2A Task"] --> B["Policy Router (Deterministic)"]
    B -->|"Tier 1: Read-Only"| C["Auto-Execute"]
    B -->|"Tier 2: Reversible Write (conf >= 0.75)"| D["Execute + 5m Undo"]
    B -->|"Tier 3: Irreversible Write"| E["Hard Human Approval Gate"]
    B -->|"Unregistered Tool"| F["Deny & Audit Log"]
```

## 3. Key Findings & Trade-Offs
- **Context Budget Rule:** Cap active MCP tools per sub-agent to **5–10 scoped tools** (~1,400–2,800 schema tokens) and delegate cross-domain tasks horizontally via A2A Agent Cards.
- **Irreversibility Rule:** High model confidence (`0.99`) NEVER overrides human approval on Tier 3 actions (`refund.execute`, `account.delete`).
- **Trade-off accepted:** Adds 1 human confirmation click on irreversible actions in exchange for zero silent destructive failures.

## 4. Run Locally
```bash
python mcp/tool_registry_bench.py
```

---
*Disclaimer: 100% synthetic personal project created outside working hours on personal hardware. Not affiliated with any current or former employer.*


## v2 Upgrade: EU AI Act (Articles 12 & 14) Audit-Trail & Human-Override Contract
- **Live Compliance Report (GitHub Pages):** <a href="https://alokyadav-pm.github.io/mcp-agent-boundary-lab/"><b>View EU AI Act Audit-Trail Gate</b></a>
- Enforces SHA-256 hash-chained audit logging (`model_version`, `prompt_sha256`, `confidence_score`, `human_approval_id`, `override_supported`) via `contracts/eu_ai_act_audit_schema.json` and `mcp/audit_trail_verifier.py`.
