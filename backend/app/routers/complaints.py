"""TRAI & Telecom Operator UCC Complaint Generator router (JSON, CSV, PDF)."""
from __future__ import annotations

from fastapi import APIRouter, HTTPException
from fastapi.responses import Response

from app.schemas import ComplaintGenerateRequest, ComplaintGenerateResponse
from app.services.complaints import generate_complaint_package, render_complaint_pdf

router = APIRouter(prefix="/api/complaints", tags=["Complaint Generator"])


@router.post("/generate", response_model=ComplaintGenerateResponse)
def generate_complaint(payload: ComplaintGenerateRequest):
    try:
        return generate_complaint_package(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))


@router.post("/export-csv")
def export_complaint_csv(payload: ComplaintGenerateRequest):
    try:
        package = generate_complaint_package(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    return Response(
        content=package.csv_preview,
        media_type="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="callshield_ucc_{payload.operator}_evidence.csv"'
        },
    )


@router.post("/export-pdf")
def export_complaint_pdf(payload: ComplaintGenerateRequest):
    try:
        package = generate_complaint_package(payload)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc))

    pdf_bytes = render_complaint_pdf(package)
    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={
            "Content-Disposition": f'attachment; filename="callshield_ucc_{payload.operator}_complaint.pdf"'
        },
    )
