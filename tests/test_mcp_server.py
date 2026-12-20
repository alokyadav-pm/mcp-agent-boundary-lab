"""CI Tests for the Working FastAPI MCP Tool Server & 8-Action Financial Policy Matrix."""
import unittest
from fastapi.testclient import TestClient
from server.mcp_server import create_mcp_app

class TestMCPGovernanceServer(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(create_mcp_app())

    def test_01_read_only_tool_allowed(self):
        r = self.client.post("/mcp/invoke", json={"tool_name": "retrieve_tx_status", "payload": {"tx_id": "TX-1"}}, headers={"Idempotency-Key": "k1"})
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["status"], "EXECUTED")

    def test_02_external_email_returns_action_preview_until_confirmed(self):
        r1 = self.client.post("/mcp/invoke", json={"tool_name": "send_external_email", "payload": {"to": "cfo@example.com"}}, headers={"Idempotency-Key": "k2a"})
        self.assertEqual(r1.json()["status"], "PREVIEW_CONFIRMATION_REQUIRED")
        r2 = self.client.post("/mcp/invoke", json={"tool_name": "send_external_email", "payload": {"to": "cfo@example.com"}, "user_confirmed": True}, headers={"Idempotency-Key": "k2b"})
        self.assertEqual(r2.json()["status"], "EXECUTED")

    def test_03_execute_refund_requires_human_approval_and_is_idempotent(self):
        r_blk = self.client.post("/mcp/invoke", json={"tool_name": "execute_refund", "payload": {"amt": 500}}, headers={"Idempotency-Key": "k3a"})
        self.assertEqual(r_blk.status_code, 403)
        r_ok = self.client.post("/mcp/invoke", json={"tool_name": "execute_refund", "payload": {"amt": 500}, "human_approval_id": "APR-99"}, headers={"Idempotency-Key": "k3b"})
        self.assertEqual(r_ok.status_code, 200)
        r_dup = self.client.post("/mcp/invoke", json={"tool_name": "execute_refund", "payload": {"amt": 500}, "human_approval_id": "APR-99"}, headers={"Idempotency-Key": "k3b"})
        self.assertTrue(r_dup.json()["idempotent_replay"])

    def test_04_delete_financial_record_permanently_blocked(self):
        r = self.client.post("/mcp/invoke", json={"tool_name": "delete_financial_record", "caller_role": "ops_manager", "payload": {"id": "REC-1"}}, headers={"Idempotency-Key": "k4"})
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["detail"], "ACTION_PERMANENTLY_BLOCKED_BY_POLICY")

if __name__ == "__main__":
    unittest.main()
