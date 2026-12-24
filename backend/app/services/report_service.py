"""Investigation Report & Draft Legal Notice generator (PDF, CSV, Excel)."""

from __future__ import annotations

import csv
import io
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import openpyxl
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.models import Complaint, Evidence, Indicator, Investigation, Report, User, Website
from app.services.graph_service import find_related_complaints


def _safe_para(text: Any) -> str:
    s = str(text or "")
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def generate_report(
    db: Session,
    complaint: Complaint,
    report_type: str = "investigation",
    analyst_observations: str = "",
    user: User | None = None,
) -> Report:
    now = datetime.now(timezone.utc)
    prefix = "LN" if report_type == "legal_notice_draft" else "RPT"
    code = f"{prefix}-{now.strftime('%Y%m%d')}-{uuid.uuid4().hex[:6].upper()}"

    indicators = db.query(Indicator).filter(Indicator.complaint_id == complaint.id).all()
    latest_inv = (
        db.query(Investigation)
        .filter(Investigation.complaint_id == complaint.id)
        .order_by(Investigation.created_at.desc() if hasattr(Investigation, "created_at") else Investigation.started_at.desc())
        .first()
    )
    related = find_related_complaints(db, complaint.id)
    evidence_items = db.query(Evidence).filter(Evidence.complaint_id == complaint.id).all()

    url_domains = {
        i.normalized_value.split("/")[2]
        for i in indicators
        if i.indicator_type == "url" and "://" in i.normalized_value and len(i.normalized_value.split("/")) > 2
    }
    dom_vals = {i.normalized_value for i in indicators if i.indicator_type == "domain"} | url_domains
    websites = []
    if dom_vals:
        websites = db.query(Website).filter(Website.domain.in_(list(dom_vals))).all()

    snapshot = {
        "report_code": code,
        "generated_at": now.isoformat(),
        "report_type": report_type,
        "case_number": complaint.case_number,
        "title": complaint.title,
        "district": complaint.district,
        "category": complaint.category,
        "loss_amount_inr": complaint.loss_amount_inr,
        "risk_score": complaint.risk_score,
        "risk_level": complaint.risk_level,
        "risk_reasons": complaint.risk_reasons,
        "indicator_count": len(indicators),
        "related_cases_count": len(related),
        "websites_count": len(websites),
        "evidence_count": len(evidence_items),
        "ai_provider": latest_inv.llm_provider if latest_inv else "fallback_local",
        "is_simulated": complaint.is_simulated,
        "disclaimer": (
            "DRAFT FOR AUTHORISED OFFICER REVIEW ONLY — Preliminary AI-assisted intelligence, "
            "not proof of criminal activity."
        ),
    }

    pdf_path = settings.reports_dir / f"{code}.pdf"
    csv_path = settings.reports_dir / f"{code}.csv"
    xlsx_path = settings.reports_dir / f"{code}.xlsx"

    _write_pdf(
        pdf_path,
        code,
        report_type,
        complaint,
        indicators,
        websites,
        related,
        evidence_items,
        latest_inv,
        analyst_observations,
        user,
    )
    _write_csv(csv_path, complaint, indicators, related, websites, evidence_items, code)
    _write_xlsx(xlsx_path, complaint, indicators, related, websites, evidence_items, code, analyst_observations)

    rep_title = (
        f"Draft Legal Notice — {complaint.case_number}"
        if report_type == "legal_notice_draft"
        else f"Investigation Report — {complaint.case_number}"
    )

    rep = Report(
        report_code=code,
        title=rep_title,
        report_type=report_type,
        complaint_id=complaint.id,
        investigation_id=latest_inv.id if latest_inv else None,
        risk_level=complaint.risk_level,
        risk_score=complaint.risk_score,
        analyst_observations=analyst_observations,
        pdf_path=str(pdf_path),
        csv_path=str(csv_path),
        xlsx_path=str(xlsx_path),
        payload_snapshot=snapshot,
        is_simulated=complaint.is_simulated,
        generated_by_id=user.id if user else None,
    )
    db.add(rep)
    db.commit()
    db.refresh(rep)
    return rep


def _write_pdf(
    out_path: Path,
    code: str,
    report_type: str,
    complaint: Complaint,
    indicators: list[Indicator],
    websites: list[Website],
    related: list[dict[str, Any]],
    evidence_items: list[Evidence],
    latest_inv: Investigation | None,
    analyst_observations: str,
    user: User | None,
) -> None:
    doc = SimpleDocTemplate(
        str(out_path),
        pagesize=A4,
        leftMargin=1.6 * cm,
        rightMargin=1.6 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )
    styles = getSampleStyleSheet()
    navy = colors.HexColor("#0B152B")
    accent = colors.HexColor("#1D4ED8")
    danger = colors.HexColor("#B91C1C")
    muted = colors.HexColor("#475569")

    h_title = ParagraphStyle("HTitle", parent=styles["Title"], textColor=navy, fontSize=18, leading=22, alignment=0)
    h_sub = ParagraphStyle("HSub", parent=styles["Normal"], textColor=accent, fontSize=9.5, spaceAfter=8)
    h_sec = ParagraphStyle("HSec", parent=styles["Heading2"], textColor=navy, fontSize=12, spaceBefore=10, spaceAfter=5)
    body = ParagraphStyle("Body", parent=styles["Normal"], fontSize=9, leading=13, textColor=colors.HexColor("#1E293B"))
    warn = ParagraphStyle("Warn", parent=styles["Normal"], fontSize=8.5, leading=12, textColor=danger, backColor=colors.HexColor("#FEE2E2"), borderPadding=6)

    story = []
    story.append(Paragraph("NETRATRACE — TAMIL NADU POLICE CYBERCRIME INTELLIGENCE", h_sub))
    heading = (
        f"DRAFT LEGAL NOTICE (AUTHORISED OFFICER REVIEW ONLY) — {_safe_para(code)}"
        if report_type == "legal_notice_draft"
        else f"CYBERCRIME INVESTIGATION REPORT — {_safe_para(code)}"
    )
    story.append(Paragraph(heading, h_title))
    story.append(Spacer(1, 6))

    sim_note = " [CONTAINS SIMULATED HACKATHON DEMO DATA]" if complaint.is_simulated else ""
    story.append(Paragraph(
        f"<b>DISCLAIMER:</b> Preliminary AI-assisted assessment for investigative prioritization only — "
        f"NOT proof of criminal activity. Draft notices require formal approval by an authorised officer.{sim_note}",
        warn,
    ))
    story.append(Spacer(1, 10))

    meta_data = [
        ["Case Number", complaint.case_number, "Risk Level", f"{complaint.risk_level} ({complaint.risk_score}/100)"],
        ["District", complaint.district, "Category", complaint.category],
        ["Reported Loss", f"INR {complaint.loss_amount_inr:,.2f}", "Status", complaint.status.upper()],
        ["Prepared By", user.full_name if user else "System Officer", "Generated UTC", datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC")],
    ]
    t = Table(meta_data, colWidths=[3.2 * cm, 5.5 * cm, 3.0 * cm, 5.8 * cm])
    t.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#E2E8F0")),
        ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#E2E8F0")),
        ("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CBD5E1")),
        ("FONTSIZE", (0, 0), (-1, -1), 8.5),
        ("FONTNAME", (0, 0), (0, -1), "Helvetica-Bold"),
        ("FONTNAME", (2, 0), (2, -1), "Helvetica-Bold"),
        ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
        ("TOPPADDING", (0, 0), (-1, -1), 4),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t)

    if report_type == "legal_notice_draft":
        story.append(Paragraph("Draft Notice Body (Template for Officer Review)", h_sec))
        story.append(Paragraph(
            f"<b>Ref:</b> {_safe_para(code)} | <b>Re:</b> Request for Preservation of Digital Records under "
            f"Section 94 BNSS / Section 69A IT Act (Preliminary Draft Only)<br/><br/>"
            f"To: Nodal Officer / Grievance Officer (Intermediary / Bank / Payment Service Provider / Telecom)<br/><br/>"
            f"With reference to cybercrime complaint <b>{_safe_para(complaint.case_number)}</b> reported in "
            f"<b>{_safe_para(complaint.district)}</b> involving alleged {_safe_para(complaint.category)} "
            f"(preliminary reported loss: INR {complaint.loss_amount_inr:,.2f}), the digital indicators listed below "
            f"have been provisionally flagged during automated intake analysis. Pending supervisory approval, "
            f"you are requested to preserve relevant logs, KYC records, transaction trails, and subscriber details "
            f"without alerting third parties until lawful direction is issued.<br/><br/>"
            f"<i>Signature (Authorised Investigating Officer — Pending Review): ________________________</i>",
            body,
        ))
    else:
        story.append(Paragraph("1. Complaint Summary", h_sec))
        story.append(Paragraph(f"<b>{_safe_para(complaint.title)}</b><br/>{_safe_para(complaint.description)}", body))
        if latest_inv and latest_inv.executive_summary:
            story.append(Paragraph("2. Multi-Agent AI Analysis Brief", h_sec))
            story.append(Paragraph(_safe_para(latest_inv.executive_summary).replace("\n", "<br/>"), body))

    story.append(Paragraph("Extracted Digital Indicators", h_sec))
    if indicators:
        rows = [["Type", "Value", "Suspicious", "Confidence"]]
        for i in indicators[:30]:
            rows.append([i.indicator_type.upper(), i.value[:65], "YES" if i.is_suspicious else "No", f"{i.confidence:.0%}"])
        it = Table(rows, colWidths=[3.0 * cm, 10.0 * cm, 2.2 * cm, 2.3 * cm])
        it.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), navy),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
        ]))
        story.append(it)
    else:
        story.append(Paragraph("No digital indicators extracted.", body))

    story.append(Paragraph("Explainable Risk Assessment", h_sec))
    reasons = complaint.risk_reasons or []
    if reasons:
        rows = [["Rule", "Points", "Explanation"]]
        for r in reasons[:12]:
            rows.append([str(r.get("rule", "")), str(r.get("points", 0)), str(r.get("detail", ""))[:85]])
        rt = Table(rows, colWidths=[5.0 * cm, 1.8 * cm, 10.7 * cm])
        rt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), accent),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ]))
        story.append(rt)

    if websites:
        story.append(Paragraph("Website Investigation Findings", h_sec))
        rows = [["Domain", "HTTPS", "SSL", "Risk", "Mode"]]
        for w in websites[:10]:
            rows.append([w.domain[:45], "Yes" if w.is_https else "No", "Valid" if w.ssl_valid else "No", f"{w.risk_level} ({w.risk_score})", w.analysis_mode])
        wt = Table(rows, colWidths=[6.5 * cm, 1.8 * cm, 1.8 * cm, 3.6 * cm, 3.8 * cm])
        wt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), navy),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
        ]))
        story.append(wt)

    if related:
        story.append(Paragraph("Correlated Complaints (Intelligence Graph Leads)", h_sec))
        for rel in related[:8]:
            shared = ", ".join(s["value"] for s in rel["shared_indicators"][:4])
            story.append(Paragraph(
                f"• <b>{_safe_para(rel['case_number'])}</b> — {_safe_para(rel['title'])} "
                f"({rel['risk_level']}) | Shared: {_safe_para(shared)}",
                body,
            ))

    if evidence_items:
        story.append(Paragraph("Digital Evidence References (SHA-256)", h_sec))
        for ev in evidence_items[:10]:
            story.append(Paragraph(
                f"• <b>{_safe_para(ev.evidence_code)}</b> — {_safe_para(ev.file_name)} | "
                f"Status: {ev.integrity_status.upper()} | SHA-256: <font size='7'>{ev.sha256_hash}</font>",
                body,
            ))

    if analyst_observations:
        story.append(Paragraph("Analyst Observations", h_sec))
        story.append(Paragraph(_safe_para(analyst_observations).replace("\n", "<br/>"), body))

    story.append(Spacer(1, 14))
    story.append(Paragraph(
        f"NETRATRACE Cybercrime Intelligence Platform  •  Tamil Nadu Police Hackathon 2026  •  Document ID: {_safe_para(code)}",
        ParagraphStyle("Foot", parent=styles["Normal"], fontSize=7.5, textColor=muted),
    ))
    doc.build(story)


def _write_csv(
    out_path: Path,
    complaint: Complaint,
    indicators: list[Indicator],
    related: list[dict[str, Any]],
    websites: list[Website],
    evidence_items: list[Evidence],
    code: str,
) -> None:
    with out_path.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["Report Code", "Case Number", "Section", "Type", "Value", "Risk / Status", "Notes"])
        w.writerow([code, complaint.case_number, "COMPLAINT", complaint.category, complaint.title, f"{complaint.risk_level} ({complaint.risk_score})", f"Loss INR {complaint.loss_amount_inr}"])
        for ind in indicators:
            w.writerow([code, complaint.case_number, "INDICATOR", ind.indicator_type, ind.value, "SUSPICIOUS" if ind.is_suspicious else "NORMAL", f"Confidence {ind.confidence}"])
        for site in websites:
            w.writerow([code, complaint.case_number, "WEBSITE", site.analysis_mode, site.normalized_url, f"{site.risk_level} ({site.risk_score})", f"HTTPS={site.is_https} SSL={site.ssl_valid}"])
        for rel in related:
            w.writerow([code, complaint.case_number, "RELATED_CASE", rel["case_number"], rel["title"], rel["risk_level"], f"{len(rel['shared_indicators'])} shared indicators"])
        for ev in evidence_items:
            w.writerow([code, complaint.case_number, "EVIDENCE", ev.evidence_code, ev.file_name, ev.integrity_status, ev.sha256_hash])


def _write_xlsx(
    out_path: Path,
    complaint: Complaint,
    indicators: list[Indicator],
    related: list[dict[str, Any]],
    websites: list[Website],
    evidence_items: list[Evidence],
    code: str,
    analyst_observations: str,
) -> None:
    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "Summary"
    ws.append(["Field", "Value"])
    ws.append(["Report Code", code])
    ws.append(["Case Number", complaint.case_number])
    ws.append(["Title", complaint.title])
    ws.append(["District", complaint.district])
    ws.append(["Category", complaint.category])
    ws.append(["Loss (INR)", complaint.loss_amount_inr])
    ws.append(["Risk Level", complaint.risk_level])
    ws.append(["Risk Score", complaint.risk_score])
    ws.append(["Analyst Observations", analyst_observations])
    ws.append(["Disclaimer", "Preliminary AI-assisted assessment — not proof of criminal activity."])

    ws_i = wb.create_sheet("Indicators")
    ws_i.append(["Type", "Value", "Normalized", "Suspicious", "Confidence", "Method"])
    for ind in indicators:
        ws_i.append([ind.indicator_type, ind.value, ind.normalized_value, ind.is_suspicious, ind.confidence, ind.extraction_method])

    ws_w = wb.create_sheet("Websites")
    ws_w.append(["URL", "Domain", "HTTPS", "SSL Valid", "Risk Level", "Risk Score", "Mode"])
    for site in websites:
        ws_w.append([site.normalized_url, site.domain, site.is_https, site.ssl_valid, site.risk_level, site.risk_score, site.analysis_mode])

    ws_r = wb.create_sheet("Related Cases")
    ws_r.append(["Case Number", "Title", "District", "Risk Level", "Shared Indicator Count"])
    for rel in related:
        ws_r.append([rel["case_number"], rel["title"], rel["district"], rel["risk_level"], len(rel["shared_indicators"])])

    ws_e = wb.create_sheet("Evidence")
    ws_e.append(["Code", "File Name", "Type", "SHA-256", "Integrity"])
    for ev in evidence_items:
        ws_e.append([ev.evidence_code, ev.file_name, ev.evidence_type, ev.sha256_hash, ev.integrity_status])

    wb.save(out_path)
