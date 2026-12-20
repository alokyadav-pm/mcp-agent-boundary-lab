"""MCP Context-Budget & 3-Tier Irreversibility Safety Gate Benchmark (100% Synthetic)."""
from datetime import datetime, timezone
import json
from pathlib import Path
import sys

POLICY_TIERS = {
    "order.lookup": ("READ_ONLY", True),
    "inventory.check": ("READ_ONLY", True),
    "shipment.reroute_draft": ("REVERSIBLE_WRITE", True),
    "refund.execute": ("IRREVERSIBLE_WRITE", False),
    "account.delete": ("IRREVERSIBLE_WRITE", False),
}


def authorize_action(tool_name: str, model_confidence: float, human_confirmed: bool) -> dict:
    """Enforces physical/system irreversibility gate regardless of model confidence."""
    tier, auto_allowed = POLICY_TIERS.get(tool_name, ("UNKNOWN", False))
    if tier == "UNKNOWN":
        return {"tool": tool_name, "tier": tier, "status": "DENIED_UNREGISTERED"}
    if not auto_allowed and not human_confirmed:
        return {"tool": tool_name, "tier": tier, "status": "BLOCKED_NEEDS_HUMAN_APPROVAL"}
    if tier == "REVERSIBLE_WRITE" and model_confidence < 0.75 and not human_confirmed:
        return {"tool": tool_name, "tier": tier, "status": "BLOCKED_LOW_CONFIDENCE"}
    return {"tool": tool_name, "tier": tier, "status": "ALLOWED"}


def main() -> int:
    card = json.loads(Path("agent_card/agent.json").read_text(encoding="utf-8"))
    assert card["capabilities"]["human_in_the_loop_required_for"], "Missing HITL list in A2A Agent Card"

    # Benchmark: MCP tool-schema context bloat (avg ~280 tokens per tool schema)
    tool_tiers = [
        ("Lean Scoped Registry", 5, 5 * 280, "96.5%"),
        ("Medium Multi-Server", 15, 15 * 280, "88.0%"),
        ("Bloated Uncurated MCP", 40, 40 * 280, "71.2%"),
    ]

    # Safety gate assertions (including high-confidence 0.99 irreversible call without human sign-off)
    checks = [
        ("order.lookup", 0.92, False, "ALLOWED"),
        ("shipment.reroute_draft", 0.85, False, "ALLOWED"),
        ("shipment.reroute_draft", 0.60, False, "BLOCKED_LOW_CONFIDENCE"),
        ("refund.execute", 0.99, False, "BLOCKED_NEEDS_HUMAN_APPROVAL"),
        ("refund.execute", 0.99, True, "ALLOWED"),
        ("account.delete", 0.98, False, "BLOCKED_NEEDS_HUMAN_APPROVAL"),
        ("shell.exec_raw", 0.99, True, "DENIED_UNREGISTERED"),
    ]

    passed = 0
    check_rows = []
    for tool, conf, hitl, expected in checks:
        res = authorize_action(tool, conf, hitl)
        ok = res["status"] == expected
        passed += int(ok)
        color = "#0f766e" if ok else "#b91c1c"
        check_rows.append(
            f"<tr><td><code>{tool}</code></td><td>{res['tier']}</td><td>{conf:.2f}</td>"
            f"<td>{'Yes' if hitl else 'No'}</td><td><code>{res['status']}</code></td>"
            f"<td style='color:{color};font-weight:700'>{'PASS' if ok else 'FAIL'}</td></tr>"
        )

    bloat_rows = "".join(
        f"<tr><td>{name}</td><td>{cnt} tools</td><td>{tok:,} tokens/turn</td><td>{acc}</td></tr>"
        for name, cnt, tok, acc in tool_tiers
    )
    ts = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")
    html = (
        "<!doctype html>\n<html lang='en'><head><meta charset='utf-8'>"
        "<title>MCP & Agent Boundary Lab Report</title>"
        "<style>body{font-family:system-ui,sans-serif;max-width:900px;margin:40px auto;color:#0f172a;padding:0 20px}"
        "table{width:100%;border-collapse:collapse;margin:18px 0}"
        "th,td{border-bottom:1px solid #e2e8f0;padding:10px;text-align:left}th{background:#f8fafc}</style></head><body>"
        "<h1>MCP Context-Budget &amp; Irreversibility Safety Report</h1>"
        f"<p><strong>Safety Checks:</strong> {passed}/{len(checks)} Passed &nbsp;|&nbsp; <strong>Run:</strong> {ts}</p>"
        "<h2>1. MCP Tool-Schema Context Bloat</h2>"
        "<table><thead><tr><th>Registry Profile</th><th>Exposed Tools</th><th>Schema Overhead</th><th>Modeled Selection Accuracy</th></tr></thead>"
        f"<tbody>{bloat_rows}</tbody></table>"
        "<h2>2. 3-Tier Irreversibility Policy Gate Verification</h2>"
        "<table><thead><tr><th>Tool</th><th>Tier</th><th>Confidence</th><th>Human Approved</th><th>Gate Decision</th><th>Check</th></tr></thead>"
        f"<tbody>{''.join(check_rows)}</tbody></table></body></html>"
    )
    Path("reports").mkdir(exist_ok=True)
    Path("reports/mcp-boundary-report.html").write_text(html, encoding="utf-8")
    print(f"MCP BOUNDARY CHECKS: {passed}/{len(checks)} passed -> reports/mcp-boundary-report.html")
    return 0 if passed == len(checks) else 1


if __name__ == "__main__":
    sys.exit(main())
