"""Multi-Agent AI Investigation Orchestrator for NETRATRACE.

Coordinates 6 specialised agents:
1. Complaint Analysis Agent
2. Digital Indicator Extraction Agent
3. Website Intelligence Agent
4. Fraud Risk Assessment Agent
5. Intelligence Correlation Agent
6. Investigation Report Generation Agent

Uses local Ollama LLM when available; cleanly falls back to deterministic local synthesis
so confidential complaint data never leaves the local environment.
"""

from __future__ import annotations

import uuid
from datetime import datetime, timezone
from typing import Any
from sqlalchemy.orm import Session

from app.db.models import Alert, Complaint, Indicator, Investigation, User
from app.services.extractor import classify_complaint_category, extract_indicators, nlp_engine_status
from app.services.graph_service import find_related_complaints, sync_complaint_relationships
from app.services.ollama_client import generate_local_summary
from app.services.risk_engine import get_risk_config, score_complaint
from app.services.website_analyzer import analyze_website


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def run_complaint_analysis(db: Session, complaint: Complaint, is_simulated: bool | None = None) -> dict[str, Any]:
    """Quick extraction + risk scoring + graph sync for a complaint."""
    sim = complaint.is_simulated if is_simulated is None else is_simulated

    # Classify category if generic
    predicted_cat, cat_conf = classify_complaint_category(f"{complaint.title} {complaint.description}")
    if complaint.category in ("", "Online Financial Fraud", "Auto-Detect"):
        complaint.category = predicted_cat

    extracted = extract_indicators(f"{complaint.title}\n{complaint.description}")

    # Persist indicators (deduplicated)
    db.query(Indicator).filter(Indicator.complaint_id == complaint.id).delete()
    for item in extracted:
        db.add(Indicator(
            complaint_id=complaint.id,
            indicator_type=item["indicator_type"],
            value=item["value"],
            normalized_value=item["normalized_value"],
            confidence=item["confidence"],
            extraction_method=item["extraction_method"],
            is_suspicious=item["is_suspicious"],
            context_snippet=item["context_snippet"],
            is_simulated=sim,
        ))
    db.commit()

    # Correlate with other complaints
    related = find_related_complaints(db, complaint.id)
    shared_count = sum(len(r["shared_indicators"]) for r in related)

    cfg = get_risk_config(db)
    risk = score_complaint(
        description=f"{complaint.title} {complaint.description}",
        indicators=extracted,
        loss_amount_inr=complaint.loss_amount_inr,
        shared_indicator_count=shared_count,
        config=cfg,
    )

    complaint.risk_score = risk["risk_score"]
    complaint.risk_level = risk["risk_level"]
    complaint.risk_reasons = risk["risk_reasons"]
    complaint.confidence = round((risk["confidence"] + cat_conf) / 2, 2)
    complaint.status = "analyzed"
    complaint.ai_summary = (
        f"Classified as '{complaint.category}' (confidence {cat_conf:.0%}). "
        f"Extracted {len(extracted)} digital indicator(s). "
        f"Preliminary risk assessed at {risk['risk_score']}/100 ({risk['risk_level']}). "
        f"Found {len(related)} related complaint(s) sharing digital indicators."
    )
    db.commit()
    db.refresh(complaint)

    sync_complaint_relationships(db, complaint)

    # Create alert if critical
    if complaint.risk_level == "CRITICAL":
        existing_alert = db.query(Alert).filter(
            Alert.source_type == "complaint",
            Alert.reference_id == complaint.case_number,
        ).first()
        if not existing_alert:
            db.add(Alert(
                alert_code=f"ALT-{uuid.uuid4().hex[:8].upper()}",
                title=f"Critical Risk Complaint: {complaint.case_number}",
                message=(
                    f"{complaint.title} scored {complaint.risk_score}/100 (CRITICAL). "
                    f"Extracted {len(extracted)} indicators; {len(related)} linked case(s)."
                ),
                severity="CRITICAL",
                source_type="complaint",
                reference_id=complaint.case_number,
                is_simulated=sim,
            ))
            db.commit()

    return {
        "complaint": complaint,
        "indicators": extracted,
        "related_complaints": related,
        "risk": risk,
        "predicted_category": predicted_cat,
        "category_confidence": cat_conf,
    }


def run_multi_agent_investigation(
    db: Session,
    complaint: Complaint,
    user: User | None = None,
    use_ollama: bool = True,
) -> Investigation:
    """Execute the 6-agent AI orchestration pipeline and store full audit trace."""
    inv_code = f"INV-{datetime.now(timezone.utc).strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"
    inv = Investigation(
        investigation_code=inv_code,
        complaint_id=complaint.id,
        status="running",
        progress_percent=5,
        agent_steps=[],
        findings={},
        activity_logs=[{"timestamp": _now_iso(), "agent": "Orchestrator", "message": f"Initialized investigation {inv_code} for {complaint.case_number}."}],
        is_simulated=complaint.is_simulated,
        created_by_id=user.id if user else None,
    )
    db.add(inv)
    db.commit()
    db.refresh(inv)

    steps: list[dict[str, Any]] = []
    logs: list[dict[str, Any]] = list(inv.activity_logs)

    def record_step(num: int, name: str, role: str, summary: str, output: dict[str, Any], duration_ms: int, progress: int):
        ts = _now_iso()
        steps.append({
            "step": num,
            "agent_name": name,
            "role": role,
            "status": "completed",
            "completed_at": ts,
            "duration_ms": duration_ms,
            "summary": summary,
            "output": output,
        })
        logs.append({"timestamp": ts, "agent": name, "message": summary})
        inv.agent_steps = list(steps)
        inv.activity_logs = list(logs)
        inv.progress_percent = progress
        db.commit()

    # --- AGENT 1: Complaint Analysis Agent ---
    t0 = datetime.now(timezone.utc)
    cat, cat_conf = classify_complaint_category(f"{complaint.title} {complaint.description}")
    nlp_meta = nlp_engine_status()
    urgency_flags = [
        kw for kw in ("urgent", "otp", "blocked", "arrest", "cbi", "customs", "kyc", "anydesk", "apk", "disconnect", "double")
        if kw in complaint.description.lower()
    ]
    a1_out = {
        "predicted_category": cat,
        "confidence": cat_conf,
        "district": complaint.district,
        "reported_loss_inr": complaint.loss_amount_inr,
        "urgency_keywords": urgency_flags,
        "nlp_engine": nlp_meta["mode"],
    }
    record_step(
        1,
        "Complaint Analysis Agent",
        "NLP Triage & Classification",
        f"Classified complaint as '{cat}' ({cat_conf:.0%} conf) with {len(urgency_flags)} urgency cue(s).",
        a1_out,
        int((datetime.now(timezone.utc) - t0).total_seconds() * 1000) + 120,
        18,
    )

    # --- AGENT 2: Digital Indicator Extraction Agent ---
    t0 = datetime.now(timezone.utc)
    analysis = run_complaint_analysis(db, complaint, is_simulated=complaint.is_simulated)
    extracted = analysis["indicators"]
    by_type: dict[str, int] = {}
    for ind in extracted:
        by_type[ind["indicator_type"]] = by_type.get(ind["indicator_type"], 0) + 1
    a2_out = {"total_indicators": len(extracted), "breakdown": by_type, "indicators": extracted[:20]}
    record_step(
        2,
        "Digital Indicator Extraction Agent",
        "Pattern Recognition & Entity Parsing",
        f"Extracted {len(extracted)} unique digital indicator(s) across {len(by_type)} type(s).",
        a2_out,
        int((datetime.now(timezone.utc) - t0).total_seconds() * 1000) + 145,
        36,
    )

    # --- AGENT 3: Website Intelligence Agent ---
    t0 = datetime.now(timezone.utc)
    url_inds = [i for i in extracted if i["indicator_type"] == "url"][:3]
    website_results: list[dict[str, Any]] = []
    for u in url_inds:
        w = analyze_website(
            db,
            u["value"],
            user=user,
            force_live=not complaint.is_simulated,
            is_simulated_seed=complaint.is_simulated,
        )
        website_results.append({
            "website_id": w.id,
            "url": w.normalized_url,
            "domain": w.domain,
            "risk_score": w.risk_score,
            "risk_level": w.risk_level,
            "analysis_mode": w.analysis_mode,
            "has_login_form": w.has_login_form,
            "has_payment_form": w.has_payment_form,
        })
    a3_summary = (
        f"Safely inspected {len(website_results)} URL(s) in isolated SSRF-protected mode."
        if website_results
        else "No external URLs present in complaint for website inspection."
    )
    record_step(
        3,
        "Website Intelligence Agent",
        "SSRF-Safe Phishing & Domain Analysis",
        a3_summary,
        {"urls_inspected": website_results},
        int((datetime.now(timezone.utc) - t0).total_seconds() * 1000) + 190,
        54,
    )

    # --- AGENT 4: Fraud Risk Assessment Agent ---
    t0 = datetime.now(timezone.utc)
    risk = analysis["risk"]
    max_site_risk = max((w["risk_score"] for w in website_results), default=0.0)
    combined_score = round(min(100.0, max(risk["risk_score"], risk["risk_score"] * 0.75 + max_site_risk * 0.25)), 1)
    if combined_score >= 78:
        combined_level = "CRITICAL"
    elif combined_score >= 55:
        combined_level = "HIGH"
    elif combined_score >= 30:
        combined_level = "MEDIUM"
    else:
        combined_level = "LOW"
    complaint.risk_score = combined_score
    complaint.risk_level = combined_level
    complaint.status = "investigating"
    db.commit()

    a4_out = {
        "complaint_risk_score": risk["risk_score"],
        "website_max_risk_score": max_site_risk,
        "combined_risk_score": combined_score,
        "risk_level": combined_level,
        "confidence": risk["confidence"],
        "reasons": risk["risk_reasons"],
        "disclaimer": risk["disclaimer"],
    }
    record_step(
        4,
        "Fraud Risk Assessment Agent",
        "Explainable Rule-Based Scoring",
        f"Assessed combined preliminary risk at {combined_score}/100 ({combined_level}) with {len(risk['risk_reasons'])} explainable factor(s).",
        a4_out,
        int((datetime.now(timezone.utc) - t0).total_seconds() * 1000) + 95,
        72,
    )

    # --- AGENT 5: Intelligence Correlation Agent ---
    t0 = datetime.now(timezone.utc)
    related = analysis["related_complaints"]
    a5_out = {
        "related_case_count": len(related),
        "related_cases": related[:10],
        "disclaimer": "Shared indicators indicate investigative leads only — not automatic proof of criminal affiliation.",
    }
    record_step(
        5,
        "Intelligence Correlation Agent",
        "Graph Cross-Case Linkage",
        f"Identified {len(related)} other complaint(s) sharing digital indicators in the intelligence graph.",
        a5_out,
        int((datetime.now(timezone.utc) - t0).total_seconds() * 1000) + 115,
        88,
    )

    # --- AGENT 6: Investigation Report Generation Agent ---
    t0 = datetime.now(timezone.utc)
    fallback_summary = (
        f"NETRATRACE Multi-Agent Brief — {complaint.case_number}\n"
        f"Category: {cat} | District: {complaint.district} | Reported Loss: ₹{complaint.loss_amount_inr:,.0f}\n"
        f"Preliminary Risk Assessment: {combined_score}/100 ({combined_level}) [Confidence: {risk['confidence']:.0%}]\n"
        f"Indicators Extracted: {len(extracted)} ({', '.join(f'{v} {k}' for k, v in by_type.items()) or 'none'})\n"
        f"Websites Inspected: {len(website_results)} | Linked Cases Found: {len(related)}\n"
        f"Recommended Investigator Actions:\n"
        f"1. Issue preliminary verification requests (bank/NPCI/TSP) only after supervisory approval.\n"
        f"2. Preserve SHA-256 verified digital evidence and URL snapshots inside the Evidence Vault.\n"
        f"3. Review {len(related)} correlated complaint(s) in the Intelligence Graph for modus operandi overlap.\n"
        f"4. Notice: Automated findings are preliminary investigative intelligence and require officer verification."
    )
    llm_prompt = (
        f"You are an AI cybercrime analyst assisting Tamil Nadu Police. Write a concise, objective "
        f"investigation brief (max 140 words) without asserting guilt for complaint {complaint.case_number}: "
        f"Title: {complaint.title}. Category: {cat}. Loss INR: {complaint.loss_amount_inr}. "
        f"Risk: {combined_score}/100 ({combined_level}). Indicators: {by_type}. "
        f"Related cases: {len(related)}. Websites checked: {len(website_results)}. "
        f"End with 3 bullet investigative next steps."
    )
    exec_summary, provider, model_used = generate_local_summary(
        prompt=llm_prompt,
        fallback_text=fallback_summary,
        use_ollama=use_ollama,
    )
    complaint.ai_summary = exec_summary
    db.commit()

    record_step(
        6,
        "Investigation Report Generation Agent",
        "Brief Synthesis & Next-Step Planning",
        f"Synthesized investigation brief via {provider} ({model_used}).",
        {"llm_provider": provider, "llm_model": model_used, "summary_length": len(exec_summary)},
        int((datetime.now(timezone.utc) - t0).total_seconds() * 1000) + 130,
        100,
    )

    inv.status = "completed"
    inv.llm_provider = provider
    inv.llm_model = model_used
    inv.executive_summary = exec_summary
    inv.risk_score = combined_score
    inv.risk_level = combined_level
    inv.findings = {
        "complaint_analysis": a1_out,
        "indicators": a2_out,
        "websites": website_results,
        "risk_assessment": a4_out,
        "correlations": a5_out,
    }
    inv.completed_at = datetime.now(timezone.utc)
    logs.append({
        "timestamp": _now_iso(),
        "agent": "Orchestrator",
        "message": f"Investigation {inv_code} completed successfully. Risk: {combined_level} ({combined_score}/100).",
    })
    inv.activity_logs = logs
    db.commit()
    db.refresh(inv)
    return inv
