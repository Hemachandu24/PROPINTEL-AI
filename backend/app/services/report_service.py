"""PDF valuation report generation (ReportLab).

Produces a professionally formatted, branded valuation report for a single
prediction. All values come from the stored prediction and the real model
metadata - nothing is hard-coded.
"""

from __future__ import annotations

import io
from datetime import datetime, timezone

from reportlab.lib import colors
from reportlab.lib.enums import TA_JUSTIFY
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    HRFlowable,
    KeepTogether,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

from app.services.model_service import DISCLAIMER, format_inr

BRAND_EMERALD = colors.HexColor("#059669")
BRAND_DEEP_GREEN = colors.HexColor("#064E3B")
BRAND_SURFACE = colors.HexColor("#F8FAFC")
BRAND_TEXT = colors.HexColor("#0F172A")
BRAND_MUTED = colors.HexColor("#64748B")


def _styles() -> dict[str, ParagraphStyle]:
    base = getSampleStyleSheet()
    return {
        "title": ParagraphStyle(
            "PropTitle", parent=base["Title"], fontSize=22, textColor=BRAND_DEEP_GREEN,
            spaceAfter=2, alignment=0, fontName="Helvetica-Bold",
        ),
        "subtitle": ParagraphStyle(
            "PropSubtitle", parent=base["Normal"], fontSize=9.5, textColor=BRAND_MUTED,
            spaceAfter=2,
        ),
        "section": ParagraphStyle(
            "PropSection", parent=base["Heading2"], fontSize=12.5, textColor=BRAND_DEEP_GREEN,
            spaceBefore=12, spaceAfter=6, fontName="Helvetica-Bold",
        ),
        "body": ParagraphStyle(
            "PropBody", parent=base["Normal"], fontSize=9.5, textColor=BRAND_TEXT,
            leading=14, alignment=TA_JUSTIFY,
        ),
        "small": ParagraphStyle(
            "PropSmall", parent=base["Normal"], fontSize=8, textColor=BRAND_MUTED, leading=11,
        ),
        "price": ParagraphStyle(
            "PropPrice", parent=base["Normal"], fontSize=24, textColor=BRAND_EMERALD,
            fontName="Helvetica-Bold", spaceAfter=2,
        ),
        "priceLabel": ParagraphStyle(
            "PropPriceLabel", parent=base["Normal"], fontSize=8.5, textColor=BRAND_MUTED,
        ),
    }


def _fmt_dt(value) -> str:
    if isinstance(value, datetime):
        dt = value if value.tzinfo else value.replace(tzinfo=timezone.utc)
    elif isinstance(value, str):
        try:
            dt = datetime.fromisoformat(value.replace("Z", "+00:00"))
        except ValueError:
            return value
    else:
        return str(value)
    return dt.strftime("%d %b %Y, %H:%M UTC")


def build_prediction_report(prediction: dict) -> bytes:
    """Render a valuation report PDF and return the raw bytes."""
    styles = _styles()
    buffer = io.BytesIO()

    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"PROPINTEL AI Valuation Report #{prediction.get('id', '')}",
        author="PROPINTEL AI",
    )

    story: list = []

    # --- Header -----------------------------------------------------------
    story.append(Paragraph("PROPINTEL AI", styles["title"]))
    story.append(
        Paragraph(
            "India Real Estate Price Prediction &amp; Intelligent Property Analytics Platform",
            styles["subtitle"],
        )
    )
    story.append(HRFlowable(width="100%", thickness=1.6, color=BRAND_EMERALD, spaceAfter=10))

    story.append(Paragraph("Property Valuation Report", styles["section"]))
    story.append(
        Paragraph(
            f"Report reference: <b>PRD-{prediction.get('id', 'N/A')}</b> &nbsp;&nbsp;|&nbsp;&nbsp; "
            f"Generated: <b>{_fmt_dt(prediction.get('predicted_at') or prediction.get('created_at'))}</b>",
            styles["small"],
        )
    )
    story.append(Spacer(1, 8))

    # --- Headline price ---------------------------------------------------
    price = float(prediction.get("predicted_price_inr") or 0)
    ppsf = prediction.get("price_per_sqft_inr")

    price_table = Table(
        [
            [
                Paragraph("ESTIMATED MARKET VALUE", styles["priceLabel"]),
                Paragraph("ESTIMATED RATE", styles["priceLabel"]),
            ],
            [
                Paragraph(format_inr(price), styles["price"]),
                Paragraph(
                    f"{format_inr(ppsf)} / sq.ft" if ppsf else "Not available",
                    styles["price"],
                ),
            ],
        ],
        colWidths=[100 * mm, 74 * mm],
    )
    price_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), BRAND_SURFACE),
                ("BOX", (0, 0), (-1, -1), 0.5, colors.HexColor("#E2E8F0")),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 8),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 8),
                ("VALIGN", (0, 0), (-1, -1), "MIDDLE"),
            ]
        )
    )
    story.append(price_table)
    story.append(Spacer(1, 6))
    story.append(
        Paragraph(
            "The estimate above is produced by the trained machine-learning model described "
            "below and reflects the property attributes you submitted.",
            styles["small"],
        )
    )

    # --- Property details -------------------------------------------------
    features = prediction.get("input_features") or _features_from_record(prediction)
    story.append(Paragraph("Submitted Property Details", styles["section"]))
    story.append(_details_table(features, styles))

    # --- Model information ------------------------------------------------
    story.append(Paragraph("Model &amp; Evaluation Information", styles["section"]))
    model = prediction.get("model") or {}
    metrics = prediction.get("metrics") or {}

    model_rows = [
        ["Model algorithm", str(prediction.get("model_name") or model.get("name") or "Multiple Linear Regression")],
        ["Model version", f"v{prediction.get('model_version_label') or model.get('version')}"],
        ["Trained on", str(model.get("trained_at") or "See ML Laboratory")],
    ]
    if metrics:
        if metrics.get("r2") is not None:
            model_rows.append(["R² score (test set)", f"{float(metrics['r2']):.4f}"])
        if metrics.get("mae") is not None:
            model_rows.append(["Mean Absolute Error", format_inr(metrics["mae"])])
        if metrics.get("rmse") is not None:
            model_rows.append(["Root Mean Squared Error", format_inr(metrics["rmse"])])
    model_rows.append(["Data provenance", str(prediction.get("data_source") or "See dataset documentation")])

    story.append(_kv_table(model_rows, styles))

    # --- Disclaimer -------------------------------------------------------
    story.append(Paragraph("Important Valuation Disclaimer", styles["section"]))
    disclaimer_box = Table(
        [[Paragraph(prediction.get("disclaimer") or DISCLAIMER, styles["body"])]],
        colWidths=[174 * mm],
    )
    disclaimer_box.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, -1), colors.HexColor("#FFF7ED")),
                ("BOX", (0, 0), (-1, -1), 0.6, colors.HexColor("#FDBA74")),
                ("LEFTPADDING", (0, 0), (-1, -1), 10),
                ("RIGHTPADDING", (0, 0), (-1, -1), 10),
                ("TOPPADDING", (0, 0), (-1, -1), 9),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 9),
            ]
        )
    )
    story.append(KeepTogether(disclaimer_box))
    story.append(Spacer(1, 10))
    story.append(HRFlowable(width="100%", thickness=0.6, color=colors.HexColor("#E2E8F0")))
    story.append(
        Paragraph(
            "Generated by PROPINTEL AI. This is an academic project artefact intended for "
            "demonstration and educational purposes.",
            styles["small"],
        )
    )

    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    return buffer.getvalue()


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def _features_from_record(prediction: dict) -> dict:
    keys = [
        "city", "locality", "property_type", "area_sqft", "bedrooms", "bathrooms",
        "balconies", "age_years", "furnishing_status", "parking",
    ]
    return {k: prediction.get(k) for k in keys if prediction.get(k) is not None}


def _pretty(label: str) -> str:
    return label.replace("_", " ").strip().capitalize()


def _details_table(features: dict, styles: dict) -> Table:
    rows = []
    for key, value in features.items():
        if value in (None, ""):
            continue
        display = f"{value:,.0f}" if isinstance(value, (int, float)) and key == "area_sqft" else str(value)
        rows.append([_pretty(key), display])
    if not rows:
        rows = [["Details", "Not provided"]]

    table = Table([[Paragraph(f"<b>{k}</b>", styles["body"]), Paragraph(v, styles["body"])] for k, v in rows],
                  colWidths=[70 * mm, 104 * mm])
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), BRAND_SURFACE),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
                ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ]
        )
    )
    return table


def _kv_table(rows: list[list[str]], styles: dict) -> Table:
    table = Table(
        [[Paragraph(f"<b>{k}</b>", styles["body"]), Paragraph(str(v), styles["body"])] for k, v in rows],
        colWidths=[70 * mm, 104 * mm],
    )
    table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), BRAND_SURFACE),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
                ("LEFTPADDING", (0, 0), (-1, -1), 8),
                ("RIGHTPADDING", (0, 0), (-1, -1), 8),
                ("TOPPADDING", (0, 0), (-1, -1), 6),
                ("BOTTOMPADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    return table


def _footer(canvas, doc) -> None:
    canvas.saveState()
    canvas.setFont("Helvetica", 7.5)
    canvas.setFillColor(BRAND_MUTED)
    canvas.drawString(18 * mm, 10 * mm, "PROPINTEL AI - Property Valuation Report")
    canvas.drawRightString(A4[0] - 18 * mm, 10 * mm, f"Page {doc.page}")
    canvas.setStrokeColor(colors.HexColor("#E2E8F0"))
    canvas.setLineWidth(0.5)
    canvas.line(18 * mm, 13 * mm, A4[0] - 18 * mm, 13 * mm)
    canvas.restoreState()
