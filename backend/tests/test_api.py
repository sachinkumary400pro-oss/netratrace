"""End-to-end verification tests for NETRATRACE REST API."""

import sys
from pathlib import Path

BASE = Path(__file__).resolve().parents[1]
SITE = BASE / ".venv" / "Lib" / "site-packages"
if SITE.exists():
    sys.path.insert(0, str(SITE))
sys.path.insert(0, str(BASE))

from fastapi.testclient import TestClient
from app.main import app


def run_all():
    with TestClient(app) as client:
        # 1. Health
        r = client.get("/api/health")
        assert r.status_code == 200, r.text
        print("[PASS] 1. Health endpoint")

        # 2. Auth guard
        r = client.get("/api/dashboard/stats")
        assert r.status_code == 401
        print("[PASS] 2. Unauthorized access blocked (401)")

        # 3. Investigator login + RBAC
        r = client.post("/api/auth/login", json={"username": "investigator", "password": "NetraOfficer@2026"})
        assert r.status_code == 200, r.text
        inv_hdr = {"Authorization": "Bearer " + r.json()["access_token"]}
        assert client.get("/api/admin/users", headers=inv_hdr).status_code == 403
        print("[PASS] 3. Investigator login & RBAC 403 enforced")

        # 4. Admin login
        r = client.post("/api/auth/login", json={"username": "admin", "password": "NetraAdmin@2026"})
        assert r.status_code == 200, r.text
        adm_hdr = {"Authorization": "Bearer " + r.json()["access_token"]}
        assert client.get("/api/admin/users", headers=adm_hdr).status_code == 200
        print("[PASS] 4. Admin login & user list access")

        # 5. Dashboard stats
        d = client.get("/api/dashboard/stats", headers=inv_hdr)
        assert d.status_code == 200 and d.json()["kpis"]["total_complaints"] >= 10
        print("[PASS] 5. Dashboard DB metrics:", d.json()["kpis"]["total_complaints"], "complaints")

        # 6. Create & analyze complaint
        c = client.post("/api/complaints", headers=inv_hdr, json={
            "title": "Test Phishing KYC Link",
            "description": "Urgent SMS http://fake-sbi-test.xyz/login pay test.scam@ybl call +91 98401 22310 ref UTR1234567890",
            "district": "Chennai",
            "loss_amount_inr": 45000,
            "auto_analyze": True,
        })
        assert c.status_code == 200, c.text
        cid = c.json()["id"]
        assert c.json()["indicator_count"] >= 4
        print("[PASS] 6. Complaint create & auto-extraction:", c.json()["indicator_count"], "indicators")

        # 7. CSV Upload
        csv_bytes = (
            "title,description,district,loss_amount_inr\n"
            "CSV Scam Test,SMS fake bill http://eb-scam-test.top pay eb.test@okaxis call 9840122310,Madurai,22000\n"
        ).encode("utf-8")
        up = client.post(
            "/api/complaints/upload",
            headers=inv_hdr,
            files={"file": ("complaints_test.csv", csv_bytes, "text/csv")},
        )
        assert up.status_code == 200 and up.json()["uploaded_count"] == 1, up.text
        csv_cid = up.json()["complaints"][0]["id"]
        print("[PASS] 7. CSV bulk complaint upload & auto-vault")

        # 8. Run 6-agent investigation
        inv = client.post("/api/investigations/run", headers=inv_hdr, json={"complaint_id": cid, "use_ollama": False})
        assert inv.status_code == 200 and len(inv.json()["agent_steps"]) == 6, inv.text
        print("[PASS] 8. Multi-agent AI orchestrator (6/6 agents completed)")

        # 9. SSRF protections
        for blocked in ("http://127.0.0.1:8000/internal", "http://169.254.169.254/latest/meta-data", "http://localhost/admin"):
            res = client.post("/api/websites/analyze", headers=inv_hdr, json={"url": blocked, "force_live": True})
            assert res.status_code == 200 and res.json()["analysis_mode"] == "blocked_ssrf", f"Failed SSRF block for {blocked}: {res.text}"
        site_id = res.json()["id"]
        print("[PASS] 9. SSRF guardrails blocked loopback/localhost/metadata IPs")

        # 10. Screenshot preview served
        shot = client.get(f"/api/websites/{site_id}/screenshot")
        assert shot.status_code == 200 and shot.headers["content-type"] == "image/png"
        print("[PASS] 10. Website visual forensic preview PNG served")

        # 11. Graph
        g = client.get("/api/graph", headers=inv_hdr).json()
        assert g["stats"]["total_nodes"] > 10 and g["stats"]["shared_indicators"] >= 1
        print("[PASS] 11. Intelligence graph:", g["stats"])

        # 12. Patrol run
        p = client.post("/api/patrol/run", headers=inv_hdr, json={"urls": []})
        assert p.status_code == 200 and p.json()["urls_analyzed"] >= 1
        print("[PASS] 12. Cyber patrolling run:", p.json()["run_code"])

        # 13. Risk evaluate
        rk = client.post("/api/risk/evaluate", headers=inv_hdr, json={
            "description": "urgent otp http://kyc-fake.xyz scam@ybl",
            "loss_amount_inr": 120000,
            "shared_indicator_count": 2,
        })
        assert rk.status_code == 200 and rk.json()["risk_level"] in ("HIGH", "CRITICAL")
        print("[PASS] 13. Explainable risk engine:", rk.json()["risk_level"], rk.json()["risk_score"])

        # 14. Evidence upload + SHA-256 verify + download
        ev = client.post(
            "/api/evidence/upload",
            headers=inv_hdr,
            files={"file": ("test_note.txt", b"forensic test payload", "text/plain")},
            data={"title": "Test Forensic Note", "evidence_type": "document", "complaint_id": str(cid)},
        )
        assert ev.status_code == 200, ev.text
        eid = ev.json()["id"]
        ver = client.post(f"/api/evidence/{eid}/verify", headers=inv_hdr)
        assert ver.status_code == 200 and ver.json()["verified"] is True
        dl = client.get(f"/api/evidence/{eid}/download", headers=inv_hdr)
        assert dl.status_code == 200 and dl.content == b"forensic test payload"
        print("[PASS] 14. Evidence SHA-256 upload, verify & download")

        # 15. Report PDF / CSV / XLSX
        rep = client.post("/api/reports/generate", headers=inv_hdr, json={
            "complaint_id": cid,
            "report_type": "investigation",
            "analyst_observations": "Verified end-to-end test.",
        })
        assert rep.status_code == 200, rep.text
        rid = rep.json()["id"]
        for fmt in ("pdf", "csv", "xlsx"):
            rd = client.get(f"/api/reports/{rid}/download/{fmt}", headers=inv_hdr)
            assert rd.status_code == 200 and len(rd.content) > 100
        # Legal notice draft
        ln = client.post("/api/reports/generate", headers=inv_hdr, json={
            "complaint_id": cid,
            "report_type": "legal_notice_draft",
            "analyst_observations": "Pending review.",
        })
        assert ln.status_code == 200
        print("[PASS] 15. Report generation (PDF/CSV/XLSX) + Draft Legal Notice")

        # 16. Admin health & audit logs
        hm = client.get("/api/admin/health-monitor", headers=adm_hdr)
        assert hm.status_code == 200 and hm.json()["database"]["status"] == "healthy"
        al = client.get("/api/admin/audit-logs", headers=adm_hdr)
        assert al.status_code == 200 and len(al.json()) >= 5
        print("[PASS] 16. Admin health monitor & audit logs")

        # Cleanup test complaints so demo DB stays clean
        assert client.delete(f"/api/complaints/{cid}", headers=inv_hdr).status_code == 200
        assert client.delete(f"/api/complaints/{csv_cid}", headers=inv_hdr).status_code == 200
        print("\nALL 16 END-TO-END NETRATRACE BACKEND TESTS PASSED!")


if __name__ == "__main__":
    run_all()
