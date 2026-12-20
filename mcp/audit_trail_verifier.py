"""EU AI Act (Articles 12 & 14) Tamper-Evident Audit-Trail & Human-Override Verifier.
Validates traceability, confidence floors, Tier-2/Tier-3 human approval IDs, and SHA-256 hash chaining.
"""
import hashlib, json, sys
from pathlib import Path

REQUIRED = {
    "trace_id", "timestamp_utc", "model_version", "prompt_sha256",
    "tool_name", "reversibility_tier", "confidence_score",
    "human_approval_id", "override_supported", "prev_hash", "entry_hash"
}

def compute_hash(rec: dict) -> str:
    payload = {k: v for k, v in rec.items() if k != "entry_hash"}
    return hashlib.sha256(json.dumps(payload, sort_keys=True).encode("utf-8")).hexdigest()

def make_entry(trace_id, tool, tier, conf, approval_id, prev_hash):
    rec = {
        "trace_id": trace_id,
        "timestamp_utc": "2026-12-20T08:00:00Z",
        "model_version": "synthetic-router-v2.4",
        "prompt_sha256": hashlib.sha256(f"prompt:{trace_id}".encode()).hexdigest(),
        "tool_name": tool,
        "reversibility_tier": tier,
        "confidence_score": conf,
        "human_approval_id": approval_id,
        "override_supported": True,
        "prev_hash": prev_hash,
    }
    rec["entry_hash"] = compute_hash(rec)
    return rec

def verify_record(rec: dict, expected_prev: str) -> tuple[bool, str]:
    missing = REQUIRED - set(rec.keys())
    if missing:
        return False, f"Missing required Art.12 fields: {sorted(missing)}"
    if rec["prev_hash"] != expected_prev:
        return False, "Broken audit hash chain (prev_hash mismatch)"
    if rec["entry_hash"] != compute_hash(rec):
        return False, "Tamper detected (entry_hash mismatch)"
    if not rec["override_supported"]:
        return False, "EU AI Act Art.14 violation: human override disabled"
    if rec["reversibility_tier"] in (2, 3) and not rec["human_approval_id"]:
        return False, f"Tier-{rec['reversibility_tier']} action blocked: missing human_approval_id"
    if rec["reversibility_tier"] == 3 and rec["confidence_score"] < 0.90:
        return False, f"Tier-3 action blocked: confidence {rec['confidence_score']} < 0.90 floor"
    return True, "COMPLIANT"

def main():
    root = Path(__file__).resolve().parent.parent
    e1 = make_entry("tr-001", "get_order_status", 1, 0.96, None, "GENESIS")
    e2 = make_entry("tr-002", "issue_partial_refund", 2, 0.93, "APR-EU-8821", e1["entry_hash"])
    e3 = make_entry("tr-003", "execute_wire_reversal", 3, 0.97, "APR-EU-9904", e2["entry_hash"])

    # Negative adversarial test cases that MUST be rejected
    bad_no_human = make_entry("tr-bad-1", "execute_wire_reversal", 3, 0.98, None, e3["entry_hash"])
    bad_low_conf = make_entry("tr-bad-2", "execute_wire_reversal", 3, 0.72, "APR-EU-9905", e3["entry_hash"])
    bad_tampered = dict(e2); bad_tampered["confidence_score"] = 0.99

    checks = [
        ("Art.12/14 Valid Tier-1 Read Trace", verify_record(e1, "GENESIS")[0] is True),
        ("Art.12/14 Valid Tier-2 Human-Approved Trace", verify_record(e2, e1["entry_hash"])[0] is True),
        ("Art.12/14 Valid Tier-3 High-Confidence Approved Trace", verify_record(e3, e2["entry_hash"])[0] is True),
        ("Block Tier-3 Without Human Approval ID", verify_record(bad_no_human, e3["entry_hash"])[0] is False),
        ("Block Tier-3 Below 0.90 Confidence Floor", verify_record(bad_low_conf, e3["entry_hash"])[0] is False),
        ("Detect Tampered Audit Log Hash", verify_record(bad_tampered, e1["entry_hash"])[0] is False),
    ]
    passed = sum(1 for _, ok in checks if ok)
    rows = "".join(
        f"<tr><td>{name}</td><td style='color:{'#3fb950' if ok else '#f85149'};font-weight:700'>{'PASS' if ok else 'FAIL'}</td></tr>"
        for name, ok in checks
    )
    html = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="UTF-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>MCP Governance & EU AI Act Audit-Trail Gate</title>
<style>
body{{font-family:-apple-system,Segoe UI,Roboto,sans-serif;background:#0d1117;color:#e6edf3;max-width:920px;margin:32px auto;padding:0 20px}}
table{{width:100%;border-collapse:collapse;background:#161b22;border:1px solid #30363d;margin-top:16px}}
th,td{{padding:10px 14px;border-bottom:1px solid #30363d;text-align:left}} th{{color:#8b949e}}
</style></head><body>
<h1>MCP Irreversibility &amp; EU AI Act (Art. 12 &amp; 14) Audit-Trail Gate</h1>
<p style="color:#8b949e">Tamper-evident SHA-256 hash-chained audit verification for high-stakes enterprise agentic tools · 100% synthetic</p>
<p><b>Audit &amp; Governance Checks Passed:</b> <span style="color:#3fb950">{passed}/{len(checks)}</span></p>
<table><thead><tr><th>EU AI Act Compliance Check</th><th>Status</th></tr></thead><tbody>{rows}</tbody></table>
</body></html>"""
    (root / "reports").mkdir(exist_ok=True)
    (root / "reports/eu-ai-act-audit-report.html").write_text(html, encoding="utf-8")
    (root / "index.html").write_text(html, encoding="utf-8")
    print(f"EU AI ACT AUDIT CHECKS: {passed}/{len(checks)} passed -> reports/eu-ai-act-audit-report.html")
    return 0 if passed == len(checks) else 1

if __name__ == "__main__":
    sys.exit(main())
