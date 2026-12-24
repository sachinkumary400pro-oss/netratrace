"""Realistic fictional demo dataset for NETRATRACE (Tamil Nadu Police Hackathon 2026).

All complaints, phone numbers, UPI IDs, emails, domains, and reports are 100%
fictional and clearly flagged with is_simulated=True.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.db.models import (
    Alert,
    AuditLog,
    Complaint,
    Evidence,
    PatrolSource,
    SystemSetting,
    User,
)
from app.services.agents import run_multi_agent_investigation
from app.services.evidence_service import store_evidence
from app.services.patrol_service import execute_patrol_run
from app.services.report_service import generate_report
from app.services.risk_engine import DEFAULT_RISK_CONFIG, RISK_CONFIG_KEY


DEMO_COMPLAINTS = [
    {
        "case_number": "TNP-CC-2026-0101",
        "title": "Fake TANGEDCO Electricity Bill Disconnection SMS Scam",
        "description": (
            "Complainant received an urgent SMS stating electricity power will be disconnected tonight "
            "unless EB bill is updated immediately at http://tangedco-eb-pay-urgent.xyz/bill-update. "
            "Caller from +91 98401 22310 instructed installing a quick support app and paying ₹4,950 via "
            "UPI ID eb.billdesk@ybl (UTR: UTR261209884120). Subsequently ₹84,500 was debited."
        ),
        "complainant_name": "R. Karthikeyan (Fictional)",
        "district": "Chennai",
        "category": "Utility / Bill Scam",
        "loss_amount_inr": 89450.0,
        "days_ago": 1,
    },
    {
        "case_number": "TNP-CC-2026-0102",
        "title": "SBI KYC Blocked Phishing Link & Unauthorized UPI Transfer",
        "description": (
            "Victim received WhatsApp alert claiming SBI bank account KYC suspended. Clicked "
            "https://sbi-kyc-verify-portal.top/login and entered OTP. Contacted support@sbi-kyc-helpdesk.xyz "
            "and phone +91 98401 22310. Money routed to kycverify99@okaxis and eb.billdesk@ybl. "
            "Transaction reference TXN88234100992, IFSC SBIN0001234."
        ),
        "complainant_name": "S. Meenakshi (Fictional)",
        "district": "Coimbatore",
        "category": "Phishing / KYC Fraud",
        "loss_amount_inr": 145000.0,
        "days_ago": 2,
    },
    {
        "case_number": "TNP-CC-2026-0103",
        "title": "Prepaid Telegram Task & YouTube Review Investment Fraud",
        "description": (
            "Approached on Telegram handle @hr_priya_tasks and channel t.me/daily_bonus_tn26 offering "
            "part-time job rating hotels. After initial ₹500 payout, complainant transferred ₹1,28,000 "
            "to UPI ID vip.taskdesk@paytm and phone 90031 77420 on https://vip-stock-profit-club.vip/register. "
            "Ref: IMPS774120938411."
        ),
        "complainant_name": "V. Arun Kumar (Fictional)",
        "district": "Madurai",
        "category": "Job & Task Scam",
        "loss_amount_inr": 128000.0,
        "days_ago": 3,
    },
    {
        "case_number": "TNP-CC-2026-0104",
        "title": "VIP Stock Trading WhatsApp Group Double-Return Scam",
        "description": (
            "Added to WhatsApp group promoted by Telegram @hr_priya_tasks promising guaranteed 3x returns "
            "through https://vip-stock-profit-club.vip/register. Transferred ₹3,40,000 to UPI vip.taskdesk@paytm "
            "and kycverify99@okaxis. Helpline email mentor@vip-stock-profit-club.vip. UTR: UTR990011223344."
        ),
        "complainant_name": "P. Lakshmi Narayanan (Fictional)",
        "district": "Trichy",
        "category": "Investment / Crypto Scam",
        "loss_amount_inr": 340000.0,
        "days_ago": 4,
    },
    {
        "case_number": "TNP-CC-2026-0105",
        "title": "Fake FedEx Customs Parcel & Digital Arrest Impersonation",
        "description": (
            "Received automated call from +91 97890 55412 claiming FedEx parcel seized by customs with "
            "narcotics. Threatened with CBI digital arrest warrant unless 'security deposit' paid at "
            "http://fedex-customs-clearance-fee.click/parcel or UPI customs.clear@ibl. Email: officer@customs-verify-in.site. "
            "Loss of ₹2,15,000 (Ref: NEFT445566778899)."
        ),
        "complainant_name": "Dr. A. Revathi (Fictional)",
        "district": "Salem",
        "category": "Digital Arrest / Impersonation",
        "loss_amount_inr": 215000.0,
        "days_ago": 5,
    },
    {
        "case_number": "TNP-CC-2026-0106",
        "title": "Fake TN e-Challan Parivahan APK Phishing Link",
        "description": (
            "SMS alert claimed pending traffic challan with link https://tn-echallan-parivahan-pay.online/fine "
            "and APK download prompt. Victim paid ₹2,500 via UPI challan.tnpay@okhdfcbank and called +91 98401 22310. "
            "Soon unauthorized ₹42,000 transferred. Ref: RRN552100994411."
        ),
        "complainant_name": "K. Senthil (Fictional)",
        "district": "Tirunelveli",
        "category": "Malicious APK / Challan Scam",
        "loss_amount_inr": 44500.0,
        "days_ago": 6,
    },
    {
        "case_number": "TNP-CC-2026-0107",
        "title": "HDFC Reward Points Expiry OTP Theft",
        "description": (
            "Email from rewards@hdfc-reward-points-claim.site warned credit card points expiring in 24 hours. "
            "Link https://hdfc-reward-points-claim.site/otp requested card number and OTP. Victim contacted "
            "phone +91 90031 77420 after ₹63,200 debit (TXN331200881122)."
        ),
        "complainant_name": "N. Divya (Fictional)",
        "district": "Vellore",
        "category": "Phishing / KYC Fraud",
        "loss_amount_inr": 63200.0,
        "days_ago": 8,
    },
    {
        "case_number": "TNP-CC-2026-0108",
        "title": "OLX Second-Hand Furniture QR Code Refund Fraud",
        "description": (
            "Buyer contacted seller from +91 97890 55412 claiming to be army officer. Sent QR code linked to "
            "UPI customs.clear@ibl saying scanning would receive ₹18,000. Instead ₹36,000 debited in two txns. "
            "Ref: UTR771199220033."
        ),
        "complainant_name": "M. Balasubramanian (Fictional)",
        "district": "Erode",
        "category": "UPI / QR Payment Fraud",
        "loss_amount_inr": 36000.0,
        "days_ago": 10,
    },
    {
        "case_number": "TNP-CC-2026-0109",
        "title": "Instagram Giveaway iPhone Shipping Fee Fraud",
        "description": (
            "Instagram handle @mega_iphone_giveaway_tn informed complainant they won an iPhone 16 Pro and "
            "requested ₹3,999 customs fee to giveaway.pay@okicici via https://gift-claim-tn26.shop/winner. "
            "Additional ₹12,000 demanded."
        ),
        "complainant_name": "T. Kavya (Fictional)",
        "district": "Thanjavur",
        "category": "Social Media / Giveaway Scam",
        "loss_amount_inr": 15999.0,
        "days_ago": 11,
    },
    {
        "case_number": "TNP-CC-2026-0110",
        "title": "Remote Access AnyDesk Customer Care Refund Scam",
        "description": (
            "Googled courier helpline and dialed +91 94440 88123. Scammer requested AnyDesk remote access to "
            "process ₹1,200 refund. Unauthorized IMPS debit of ₹29,500 to kycverify99@okaxis. Ref: IMPS112299884455."
        ),
        "complainant_name": "G. Prakash (Fictional)",
        "district": "Chennai",
        "category": "Remote Access / Tech Support Fraud",
        "loss_amount_inr": 29500.0,
        "days_ago": 12,
    },
]


def seed_database(db: Session) -> None:
    """Idempotently populate initial users, settings, patrol sources, and fictional demo cases."""
    # 1. Users
    admin = db.query(User).filter(User.username == "admin").first()
    if not admin:
        admin = User(
            username="admin",
            email="admin@netratrace.tnpolice.demo",
            full_name="SP Anitha Sundaram (Admin)",
            badge_number="TNP-HQ-001",
            department="Cyber Crime Wing HQ, Chennai",
            role="admin",
            hashed_password=hash_password("NetraAdmin@2026"),
            is_active=True,
        )
        db.add(admin)

    investigator = db.query(User).filter(User.username == "investigator").first()
    if not investigator:
        investigator = User(
            username="investigator",
            email="inspector.vel@netratrace.tnpolice.demo",
            full_name="Insp. Velmurugan K.",
            badge_number="TNP-CC-204",
            department="Cyber Crime Investigation Cell, Chennai",
            role="investigator",
            hashed_password=hash_password("NetraOfficer@2026"),
            is_active=True,
        )
        db.add(investigator)
    db.commit()
    db.refresh(admin)
    db.refresh(investigator)

    # 2. System settings
    if not db.query(SystemSetting).filter(SystemSetting.key == RISK_CONFIG_KEY).first():
        db.add(SystemSetting(
            key=RISK_CONFIG_KEY,
            value=DEFAULT_RISK_CONFIG,
            description="Configurable weights and severity thresholds for the explainable risk engine.",
        ))
    if not db.query(SystemSetting).filter(SystemSetting.key == "ai_config").first():
        db.add(SystemSetting(
            key="ai_config",
            value={
                "ollama_enabled": True,
                "ollama_base_url": "http://127.0.0.1:11434",
                "ollama_model": "llama3.2",
                "local_only_processing": True,
                "external_ai_allowed": False,
            },
            description="Local-first AI & Ollama configuration (no external data egress).",
        ))
    if not db.query(SystemSetting).filter(SystemSetting.key == "patrol_settings").first():
        db.add(SystemSetting(
            key="patrol_settings",
            value={
                "auto_patrol_enabled": True,
                "default_interval_minutes": 60,
                "ssrf_protection_strict": True,
                "alert_on_high_risk": True,
            },
            description="Automated cyber patrolling and guardrail defaults.",
        ))
    db.commit()

    # 3. Patrol sources
    if db.query(PatrolSource).count() == 0:
        sources = [
            PatrolSource(
                name="TN Cyber Wing Public Watchlist (Simulated)",
                source_type="phishing_watchlist",
                source_url="https://internal-feed.tnpolice.demo/watchlist",
                description="Simulated regional phishing & utility scam feed for hackathon demo.",
                schedule_interval_minutes=30,
                is_active=True,
                is_simulated=True,
            ),
            PatrolSource(
                name="National Phishing Indicator Feed (Simulated)",
                source_type="public_feed",
                source_url="https://internal-feed.tnpolice.demo/public-indicators",
                description="Authorised open-source phishing domain telemetry (simulated offline).",
                schedule_interval_minutes=60,
                is_active=True,
                is_simulated=True,
            ),
            PatrolSource(
                name="Officer-Submitted Suspicious URL Queue",
                source_type="submitted_urls",
                source_url=None,
                description="URLs manually escalated by field officers and complaint intake.",
                schedule_interval_minutes=15,
                is_active=True,
                is_simulated=False,
            ),
        ]
        db.add_all(sources)
        db.commit()

    # 4. Seed complaints, multi-agent investigations, evidence, patrol run, report
    if db.query(Complaint).count() == 0:
        now = datetime.now(timezone.utc)
        created_complaints: list[Complaint] = []
        for idx, item in enumerate(DEMO_COMPLAINTS):
            c = Complaint(
                case_number=item["case_number"],
                title=item["title"],
                description=item["description"],
                complainant_name=item["complainant_name"],
                district=item["district"],
                category=item["category"],
                source="seed_demo",
                loss_amount_inr=item["loss_amount_inr"],
                status="new",
                is_simulated=True,
                reported_at=now - timedelta(days=item["days_ago"]),
                created_at=now - timedelta(days=item["days_ago"]),
                assigned_to_id=investigator.id if idx % 2 == 0 else admin.id,
            )
            db.add(c)
            created_complaints.append(c)
        db.commit()

        # Run full multi-agent investigation on first 4 & quick analysis on all
        from app.services.agents import run_complaint_analysis
        for idx, c in enumerate(created_complaints):
            db.refresh(c)
            if idx < 4:
                run_multi_agent_investigation(db, c, user=investigator, use_ollama=False)
            else:
                run_complaint_analysis(db, c, is_simulated=True)

        # Re-score first 4 after all indicators exist so cross-case links reflect cleanly
        for c in created_complaints[:4]:
            run_complaint_analysis(db, c, is_simulated=True)

        # Sample evidence vaulted with SHA-256
        sample_ev_1 = (
            "NETRATRACE SIMULATED EVIDENCE FILE\n"
            "Case: TNP-CC-2026-0101\n"
            "Type: SMS Header & Phishing Message Capture (Fictional)\n"
            "Sender: VM-TNGDCO\n"
            "Body: Dear Consumer, your EB power will be disconnected at 9:30 PM. Update at http://tangedco-eb-pay-urgent.xyz/bill-update or call 9840122310.\n"
        ).encode("utf-8")
        store_evidence(
            db,
            title="Captured SMS Alert — Fake TANGEDCO Notice (Simulated)",
            file_name="sms_capture_tnp_0101.txt",
            data=sample_ev_1,
            evidence_type="document",
            description="Fictional SMS screenshot transcript submitted during complaint intake.",
            complaint_id=created_complaints[0].id,
            user=investigator,
            is_simulated=True,
        )

        sample_ev_2 = (
            "CASE,CHANNEL,UPI_ID,UTR,AMOUNT_INR,NOTE\n"
            "TNP-CC-2026-0102,UPI,kycverify99@okaxis,TXN88234100992,145000,Simulated demo transaction log\n"
            "TNP-CC-2026-0104,UPI,vip.taskdesk@paytm,UTR990011223344,340000,Simulated demo transaction log\n"
        ).encode("utf-8")
        store_evidence(
            db,
            title="Bank Statement Extract — Simulated Trail",
            file_name="bank_trail_extract_sim.csv",
            data=sample_ev_2,
            evidence_type="log",
            description="Fictional bank statement rows for SHA-256 integrity demonstration.",
            complaint_id=created_complaints[1].id,
            user=investigator,
            is_simulated=True,
        )

        # Sample patrol run
        first_source = db.query(PatrolSource).first()
        execute_patrol_run(db, source=first_source, submitted_urls=[], user=admin)

        # Sample report & draft legal notice
        generate_report(
            db,
            created_complaints[0],
            report_type="investigation",
            analyst_observations="Simulated hackathon investigation report demonstrating shared phone +91 98401 22310 and UPI eb.billdesk@ybl across multiple complaints.",
            user=investigator,
        )
        generate_report(
            db,
            created_complaints[1],
            report_type="legal_notice_draft",
            analyst_observations="Draft preservation notice pending Supervisory Officer review and signature.",
            user=admin,
        )

        # Ensure initial audit entry
        db.add(AuditLog(
            user_id=admin.id,
            username=admin.username,
            role=admin.role,
            action="SYSTEM_SEED_COMPLETE",
            resource_type="system",
            resource_id="bootstrap",
            status="success",
            details={"complaints_seeded": len(created_complaints), "is_simulated": True},
        ))
        db.commit()
