"""TRAI & Indian Telecom Operator UCC Complaint Generator (Email, Summary, Evidence, CSV, PDF)."""
from __future__ import annotations

import csv
from datetime import datetime, timezone
import io
from typing import Dict, List

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

from app.schemas import ComplaintGenerateRequest, ComplaintGenerateResponse, IncidentWindowAssessment
from app.services.normalization import normalize_indian_number


OPERATOR_METADATA: Dict[str, Dict] = {
    "jio": {
        "display_name": "Reliance Jio Infocomm Limited (Jio)",
        "channels": [
            "TRAI DND App (Recommended official channel)",
            "SMS to 1909 or Call 1909 from the affected Jio number",
            "MyJio App -> DND / Report UCC Spam section",
            "Jio Customer Care / Nodal Officer portal (verify current address on jio.com or trai.gov.in)",
        ],
        "recipient_label": "Jio UCC / DND Redressal Team",
    },
    "trai": {
        "display_name": "Telecom Regulatory Authority of India (TRAI) — TCCCPR UCC Template",
        "channels": [
            "TRAI DND App (iOS / Android)",
            "Short code 1909 (SMS or Call from receiving number)",
            "Your Telecom Service Provider's official UCC portal / Appellate Authority",
        ],
        "recipient_label": "Telecom Service Provider UCC Redressal Desk (under TRAI TCCCPR)",
    },
    "airtel": {
        "display_name": "Bharti Airtel Limited (Airtel)",
        "channels": [
            "TRAI DND App",
            "SMS/Call 1909 from the affected Airtel number",
            "Airtel Thanks App -> Report Spam / UCC",
            "Airtel Nodal / Appellate Authority (verify current email on airtel.in)",
        ],
        "recipient_label": "Airtel UCC / DND Redressal Team",
    },
    "vi": {
        "display_name": "Vodafone Idea Limited (Vi)",
        "channels": [
            "TRAI DND App",
            "SMS/Call 1909 from the affected Vi number",
            "Vi App -> Help & Support -> Report UCC / DND",
            "Vi Customer Care / Nodal Officer (verify current email on myvi.in)",
        ],
        "recipient_label": "Vi UCC / DND Redressal Team",
    },
    "bsnl": {
        "display_name": "Bharat Sanchar Nigam Limited (BSNL)",
        "channels": [
            "TRAI DND App",
            "SMS/Call 1909 from the affected BSNL number",
            "BSNL Selfcare Portal / Customer Care",
        ],
        "recipient_label": "BSNL UCC / DND Redressal Team",
    },
    "other": {
        "display_name": "Indian Telecom Service Provider (General TCCCPR Template)",
        "channels": [
            "TRAI DND App",
            "SMS/Call 1909 from the affected number",
            "Your Telecom Service Provider's official app or customer care portal",
        ],
        "recipient_label": "Telecom Service Provider UCC / DND Redressal Desk",
    },
}

REGULATORY_GUIDANCE = [
    "7-Day Actionable Complaint Window: Under TRAI's TCCCPR Amendments (Feb 2025, PR 11/2025; reaffirmed in Third Amendment Sept 2026, PR 119/2026), UCC complaints filed within 7 days of receiving the call/SMS are treated as valid actionable complaints. Submissions older than 7 days are recorded as informational reports (older 3-day guides are superseded).",
    "Unregistered 10-Digit Mobile Numbers: Ordinary 10-digit mobile numbers are not permitted for telemarketing. Prior DND registration is NOT required to file a valid UCC complaint against an unregistered 10-digit sender.",
    "Designated Number Series: Promotional telemarketing belongs on the 140 series (DND preferences apply), while regulated service/transactional calls use 1600/1601 series. Undeclared automated/robocall (A2P) calls are treated as UCC.",
    "15-Day Appeal Right: Under TRAI TCCCPR (Third Amendment) Regulations, 2026 (Reg 23(1)(c)), if you are dissatisfied with how your operator closed a complaint—or received no resolution within 15 days—you may appeal to the operator's Appellate Authority within 15 days via the TRAI DND app, operator portal, or 1909.",
    "Verify Current Notices: Regulatory rules and operator contact endpoints can be updated by TRAI; always confirm current procedures on trai.gov.in before submission.",
]

AUTHORIZATION_NOTICE = (
    "USER AUTHORIZATION REQUIRED: CallShield India prepares structured complaint drafts and evidence "
    "packages for your review only. It NEVER submits complaints automatically to TRAI or any telecom operator."
)


def _ensure_utc(dt: datetime) -> datetime:
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def generate_complaint_package(payload: ComplaintGenerateRequest) -> ComplaintGenerateResponse:
    op_meta = OPERATOR_METADATA.get(payload.operator, OPERATOR_METADATA["other"])
    complainant_norm = normalize_indian_number(payload.complainant_number)
    now = datetime.now(timezone.utc)

    assessments: List[IncidentWindowAssessment] = []
    evidence_list: List[str] = []
    normalized_rows: List[Dict] = []

    for idx, inc in enumerate(payload.incidents, start=1):
        caller_norm = normalize_indian_number(inc.phone_number)
        ts_utc = _ensure_utc(inc.call_timestamp)
        days_elapsed = max(0, (now - ts_utc).days)
        if days_elapsed <= 7:
            eligibility = "actionable_complaint"
            win_note = f"Within 7-day TRAI actionable complaint window ({days_elapsed} day(s) elapsed)."
        else:
            eligibility = "informational_report"
            win_note = (
                f"Exceeds 7-day actionable window ({days_elapsed} day(s) elapsed). "
                "May be logged by the operator as an informational spam report."
            )

        assessments.append(
            IncidentWindowAssessment(
                normalized_number=caller_norm.normalized_number,
                call_timestamp=ts_utc,
                days_elapsed=days_elapsed,
                eligibility=eligibility,
                note=win_note,
            )
        )

        ev_text = (
            f"Incident #{idx}: Call from {caller_norm.display_number} ({caller_norm.number_type}) "
            f"on {ts_utc.strftime('%Y-%m-%d %H:%M UTC')} — Category: {inc.category}."
        )
        if inc.caller_id_label:
            ev_text += f" Displayed Caller-ID (unverified): '{inc.caller_id_label}'."
        if inc.evidence_note:
            ev_text += f" Evidence ref: {inc.evidence_note}."
        evidence_list.append(ev_text)

        normalized_rows.append({
            "index": idx,
            "caller_number": caller_norm.normalized_number,
            "caller_display": caller_norm.display_number,
            "number_type": caller_norm.number_type,
            "call_timestamp_utc": ts_utc.strftime("%Y-%m-%d %H:%M:%S UTC"),
            "category": inc.category,
            "caller_id_label": inc.caller_id_label or "",
            "description": inc.description.strip(),
            "evidence_note": inc.evidence_note or "",
            "window_status": eligibility,
        })

    actionable_count = sum(1 for a in assessments if a.eligibility == "actionable_complaint")
    unique_callers = sorted({r["caller_display"] for r in normalized_rows})

    email_subject = (
        f"Formal UCC / Unsolicited Commercial Communication Complaint — "
        f"Subscriber {complainant_norm.display_number} ({len(normalized_rows)} incident(s))"
    )

    incident_lines = []
    for row in normalized_rows:
        line = (
            f"  {row['index']}. Calling Number: {row['caller_display']} [{row['number_type']}]\n"
            f"     Date & Time: {row['call_timestamp_utc']}\n"
            f"     Category: {row['category']}\n"
            f"     Details: {row['description']}\n"
            f"     Window Status: {row['window_status']}"
        )
        if row["caller_id_label"]:
            line += f"\n     Observed Caller-ID Label (unverified): {row['caller_id_label']}"
        if row["evidence_note"]:
            line += f"\n     Attached/Reference Evidence: {row['evidence_note']}"
        incident_lines.append(line)

    email_body = (
        f"To,\n{op_meta['recipient_label']}\n{op_meta['display_name']}\n\n"
        f"Subject: {email_subject}\n\n"
        f"Dear Sir/Madam,\n\n"
        f"I am writing to register a formal complaint regarding Unsolicited Commercial Communication (UCC) / "
        f"suspected spam calls received on my mobile connection under the TRAI Telecom Commercial "
        f"Communications Customer Preference Regulations (TCCCPR), 2018 (as amended in 2025 and 2026).\n\n"
        f"Subscriber Details:\n"
        f"  - Name: {payload.complainant_name}\n"
        f"  - Affected Mobile Number: {complainant_norm.display_number}\n"
        f"  - Telecom Circle / Location: {payload.complainant_circle}\n"
        f"  - DND Preference Registered: {'Yes' if payload.dnd_registered else 'No / Not Applicable for Unregistered Senders'}\n\n"
        f"Incident Details ({len(normalized_rows)} total; {actionable_count} within 7-day actionable window):\n"
        + "\n\n".join(incident_lines)
        + "\n\nRequested Action:\n"
        "  1. Register this complaint and issue a Complaint Reference / Docket ID.\n"
        "  2. Verify the originating Call Detail Records (CDRs) and take appropriate regulatory action "
        "against the sender(s) under TRAI TCCCPR.\n"
        "  3. Communicate the action taken within the statutory timeframe.\n\n"
        f"Prepared via CallShield India (user-reviewed draft). Please confirm receipt.\n\n"
        f"Sincerely,\n{payload.complainant_name}\n{complainant_norm.display_number}\n"
    )

    complaint_summary = (
        f"Operator Template: {op_meta['display_name']}\n"
        f"Subscriber: {payload.complainant_name} ({complainant_norm.display_number}, {payload.complainant_circle})\n"
        f"Total Incidents: {len(normalized_rows)} | Actionable (<=7 days): {actionable_count} | "
        f"Informational (>7 days): {len(normalized_rows) - actionable_count}\n"
        f"Distinct Reported Numbers: {', '.join(unique_callers)}"
    )

    csv_buf = io.StringIO()
    writer = csv.DictWriter(
        csv_buf,
        fieldnames=[
            "index",
            "caller_number",
            "number_type",
            "call_timestamp_utc",
            "category",
            "caller_id_label",
            "description",
            "evidence_note",
            "window_status",
        ],
    )
    writer.writeheader()
    for row in normalized_rows:
        writer.writerow({k: row[k] for k in writer.fieldnames})
    csv_text = csv_buf.getvalue()

    return ComplaintGenerateResponse(
        operator=payload.operator,
        operator_display_name=op_meta["display_name"],
        filing_channels=op_meta["channels"],
        regulatory_guidance=REGULATORY_GUIDANCE,
        authorization_notice=AUTHORIZATION_NOTICE,
        window_assessments=assessments,
        email_subject=email_subject,
        email_body=email_body,
        complaint_summary=complaint_summary,
        evidence_list=evidence_list,
        csv_preview=csv_text,
    )


def render_complaint_pdf(package: ComplaintGenerateResponse) -> bytes:
    """Render a clean, printable PDF complaint report using ReportLab."""
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=18 * mm,
        bottomMargin=18 * mm,
        title="CallShield India — UCC Complaint Report",
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "CSTitle",
        parent=styles["Heading1"],
        fontSize=16,
        textColor=colors.HexColor("#0f172a"),
        spaceAfter=6,
    )
    heading_style = ParagraphStyle(
        "CSHeading",
        parent=styles["Heading2"],
        fontSize=11,
        textColor=colors.HexColor("#0e7490"),
        spaceBefore=10,
        spaceAfter=4,
    )
    body_style = ParagraphStyle(
        "CSBody",
        parent=styles["BodyText"],
        fontSize=9.5,
        leading=13.5,
        textColor=colors.HexColor("#1e293b"),
    )
    small_style = ParagraphStyle(
        "CSSmall",
        parent=styles["BodyText"],
        fontSize=8.5,
        leading=12,
        textColor=colors.HexColor("#475569"),
    )

    story = [
        Paragraph("CallShield India — UCC Complaint Evidence Package", title_style),
        Paragraph(
            f"Generated: {datetime.now(timezone.utc).strftime('%Y-%m-%d %H:%M UTC')} | "
            f"Target: {package.operator_display_name}",
            small_style,
        ),
        Spacer(1, 6),
        Paragraph(package.authorization_notice, small_style),
        Paragraph("1. Complaint Summary", heading_style),
    ]
    for line in package.complaint_summary.split("\n"):
        story.append(Paragraph(line.replace("&", "&amp;").replace("<", "&lt;"), body_style))

    story.append(Paragraph("2. Reporting Window Assessment (TRAI 7-Day Rule)", heading_style))
    table_data = [["Number", "Call Time (UTC)", "Days", "Status"]]
    for a in package.window_assessments:
        table_data.append([
            a.normalized_number,
            a.call_timestamp.strftime("%Y-%m-%d %H:%M"),
            str(a.days_elapsed),
            "Actionable (<=7d)" if a.eligibility == "actionable_complaint" else "Report (>7d)",
        ])
    tbl = Table(table_data, colWidths=[38 * mm, 42 * mm, 18 * mm, 72 * mm])
    tbl.setStyle(
        TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#0f172a")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 8.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#cbd5e1")),
            ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
            ("PADDING", (0, 0), (-1, -1), 5),
        ])
    )
    story.append(tbl)

    story.append(Paragraph("3. Formal Draft Letter / Email", heading_style))
    for para in package.email_body.split("\n\n"):
        escaped = para.replace("&", "&amp;").replace("<", "&lt;").replace("\n", "<br/>")
        story.append(Paragraph(escaped, body_style))
        story.append(Spacer(1, 4))

    story.append(Paragraph("4. Evidence Checklist", heading_style))
    for item in package.evidence_list:
        story.append(Paragraph(f"• {item.replace('&', '&amp;').replace('<', '&lt;')}", body_style))

    story.append(Paragraph("5. Regulatory Guidance", heading_style))
    for note in package.regulatory_guidance:
        story.append(Paragraph(f"• {note.replace('&', '&amp;').replace('<', '&lt;')}", small_style))

    doc.build(story)
    return buffer.getvalue()
