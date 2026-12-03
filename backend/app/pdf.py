"""PDF maintenance reports (reportlab)."""
from __future__ import annotations

import io

import pandas as pd
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle


def _styles():
    ss = getSampleStyleSheet()
    ss.add(ParagraphStyle(name="TitleBlue", fontName="Helvetica-Bold",
                          fontSize=18, textColor=colors.HexColor("#123c8a")))
    ss.add(ParagraphStyle(name="Sub", fontName="Helvetica", fontSize=10,
                          textColor=colors.HexColor("#444444")))
    return ss


def _footer(canvas, doc):
    canvas.setFont("Helvetica", 8)
    canvas.drawString(20 * mm, 12 * mm,
                      "Transponder AI — rapport de maintenance (hypothèses à vérifier, pas des causes certaines)")


def maintenance_pdf(df: pd.DataFrame, cfg: dict) -> io.BytesIO:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title="Rapport de maintenance")
    story = []
    styles = _styles()
    story.append(Paragraph("Rapport de maintenance — Transpondeurs", styles["TitleBlue"]))
    story.append(Paragraph(f"Généré le {pd.Timestamp.now().strftime('%d/%m/%Y %H:%M')} · "
                           f"{len(df)} transpondeurs analysés · seuils configurables appliqués", styles["Sub"]))
    story.append(Spacer(1, 8))

    risky = df.loc[:, ~df.columns.duplicated()].copy()
    risky = risky[risky["risk_level"] != "Normal"].copy()
    risky["priority"] = risky["risk_level"].map(
        {"Critical": 1, "High Risk": 2, "Medium Risk": 3, "Low Risk": 4}).fillna(5)
    risky = risky.sort_values(["priority", "risk_score"], ascending=[True, False])

    head = ["ID", "Segment", "Risque", "Score", "Diagnostic", "Solution"]
    rows = [head]
    for _, r in risky.head(120).iterrows():
        d = (r.get("diagnostics") or [{}])[0] if isinstance(r.get("diagnostics"), list) else {}
        rows.append([str(r["transponder_id"]), str(r["segment_id"]), str(r["risk_level"]),
                     f'{r.get("risk_score", 0):.0f}', _ws(d.get("diagnostic", "")), _ws(d.get("solution", ""))])
    table = Table(rows, colWidths=[22 * mm, 22 * mm, 20 * mm, 13 * mm, 47 * mm, 51 * mm])
    table.setStyle(TableStyle([
        ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#123c8a")),
        ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
        ("FONTSIZE", (0, 0), (-1, -1), 7.5),
        ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
        ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#c9cfd8")),
        ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#f2f5fb")]),
    ]))
    story.append(table)
    story.append(Spacer(1, 8))
    story.append(Paragraph(
        "NB : diagnostics = hypothèses fondées sur des règles techniques et un score de "
        "détection d'anomalies (IsolationForest). Aucun label de panne réelle n'existe dans les données.",
        styles["Sub"]))
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    buf.seek(0)
    return buf


def transponder_pdf(row: pd.Series, cfg: dict, fleet: pd.DataFrame) -> io.BytesIO:
    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, title=f"Diagnostic {row.transponder_id}")
    styles = _styles()
    story = [Paragraph(f"Diagnostic IA — Transpondeur {row.transponder_id}", styles["TitleBlue"]),
             Paragraph(f"Segment {row.segment_id} · POS {row.segment_pos} · feuille {row.sheet}", styles["Sub"]),
             Spacer(1, 8)]
    fields = ["battery_voltage", "energy_mah", "events", "no_ack_events",
              "timing_packets", "resets", "retransmissions", "risk_score", "risk_level"]
    rows = [["Champ", "Valeur"]] + [[f, _fmt(row.get(f))] for f in fields]
    t = Table(rows, colWidths=[60 * mm, 80 * mm])
    t.setStyle(TableStyle([("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#123c8a")),
                           ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                           ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#c9cfd8"))]))
    story += [t, Spacer(1, 10)]
    story.append(Paragraph("Facteurs IA influents", styles["Heading3"]))
    factors = row.get("feature_contribution") or []
    if isinstance(factors, str):
        import json as _json
        try:
            factors = _json.loads(factors)
        except Exception:
            factors = []
    if not isinstance(factors, list):
        factors = []
    story.append(Paragraph(", ".join(f"{x.get('feature','')} ({x.get('weight',0):.0f} %)" for x in factors) or "-", styles["Sub"]))
    story.append(Spacer(1, 8))
    story.append(Paragraph("Diagnostic et solutions", styles["Heading3"]))
    for d in row["diagnostics"]:
        story.append(Paragraph(f"• {d['diagnostic']}<br/>→ {d['solution']}", styles["Sub"]))
        story.append(Spacer(1, 4))
    story.append(Spacer(1, 6))
    story.append(Paragraph("Hypothèses à vérifier, pas des causes certaines. Aucun label de panne dans le dataset.", styles["Sub"]))
    doc.build(story, onFirstPage=_footer, onLaterPages=_footer)
    buf.seek(0)
    return buf


def _fmt(v):
    try:
        return f"{float(v):.3f}"
    except (TypeError, ValueError):
        return str(v)


def _ws(s: str) -> str:
    fr, _, en = s.partition("|")
    return fr.strip() or s
