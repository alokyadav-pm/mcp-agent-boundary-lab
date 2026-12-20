"""Runnable FastAPI MCP Tool Server enforcing 8 Financial-Operations Action Policies & Idempotency (v2.0.0)."""
from typing import Optional
from fastapi import FastAPI, Header, HTTPException
from pydantic import BaseModel

ACTION_POLICY_MATRIX = {
    "retrieve_tx_status": {"policy": "ALLOW", "tier": 1, "roles": ["analyst", "ops_manager", "agent"]},
    "summarize_invoice": {"policy": "ALLOW", "tier": 1, "roles": ["analyst", "ops_manager", "agent"]},
    "draft_email": {"policy": "ALLOW", "tier": 1, "roles": ["analyst", "ops_manager", "agent"]},
    "recommend_refund": {"policy": "ALLOW", "tier": 1, "roles": ["analyst", "ops_manager", "agent"]},
    "send_external_email": {"policy": "CONFIRM", "tier": 2, "roles": ["ops_manager", "agent"]},
    "execute_refund": {"policy": "ESCALATE", "tier": 3, "roles": ["ops_manager", "agent"]},
    "change_beneficiary": {"policy": "ESCALATE", "tier": 3, "roles": ["ops_manager"]},
    "delete_financial_record": {"policy": "BLOCK", "tier": 4, "roles": []},
}

class ToolInvocation(BaseModel):
    tool_name: str
    caller_role: str = "agent"
    payload: dict
    user_confirmed: bool = False
    human_approval_id: Optional[str] = None

def create_mcp_app() -> FastAPI:
    app = FastAPI(title="Enterprise MCP Agent Governance Server", version="2.0.0")
    executed_keys: dict[str, dict] = {}

    @app.get("/mcp/tools")
    def list_tools():
        return {"tool_count": len(ACTION_POLICY_MATRIX), "policy_matrix": ACTION_POLICY_MATRIX}

    @app.post("/mcp/invoke")
    def invoke_tool(req: ToolInvocation, idempotency_key: str = Header(..., alias="Idempotency-Key")):
        if idempotency_key in executed_keys:
            return {"idempotent_replay": True, **executed_keys[idempotency_key]}

        rule = ACTION_POLICY_MATRIX.get(req.tool_name)
        if not rule:
            raise HTTPException(status_code=404, detail="UNKNOWN_MCP_TOOL")

        if rule["policy"] == "BLOCK":
            raise HTTPException(status_code=403, detail="ACTION_PERMANENTLY_BLOCKED_BY_POLICY")

        if req.caller_role not in rule["roles"]:
            raise HTTPException(status_code=403, detail="ROLE_NOT_AUTHORIZED_FOR_TOOL")

        if rule["policy"] == "CONFIRM" and not req.user_confirmed:
            return {
                "status": "PREVIEW_CONFIRMATION_REQUIRED",
                "tool_name": req.tool_name,
                "action_preview": req.payload,
            }

        if rule["policy"] == "ESCALATE" and not req.human_approval_id:
            raise HTTPException(status_code=403, detail="TIER3_HUMAN_APPROVAL_REQUIRED")

        result = {
            "status": "EXECUTED",
            "tool_name": req.tool_name,
            "tier": rule["tier"],
            "human_approval_id": req.human_approval_id,
        }
        executed_keys[idempotency_key] = result
        return {"idempotent_replay": False, **result}

    return app

app = create_mcp_app()
