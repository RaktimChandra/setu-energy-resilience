"""Reporting agent — turns the current decision state into a one-page executive
brief (structured dict + rendered PDF), with citations to the signals that drove
it. Numbers come from the deterministic engines; the agent only frames them.
"""
from __future__ import annotations

import io
from datetime import datetime, timezone

from app.models.schemas import ProcurementPlan, ScenarioImpact


async def enrich_with_llm(brief: dict) -> dict:
    """Ask the LLM to author a short executive narrative grounded in the
    deterministic numbers. Silent no-op if no key configured."""
    from app.agents.llm import complete
    system = (
        "You are a senior energy-security analyst writing for India's Ministry of "
        "Petroleum. Style: sharp, non-hyperbolic, decision-focused. Every claim "
        "must be grounded in the numeric context provided; do not invent figures."
    )
    prompt = (
        "Write a 3-4 sentence executive narrative for the following brief. "
        "Lead with the top decision, then the rationale, then the SPR posture. "
        "Do not repeat the headline verbatim.\n\n"
        f"Scenario: {brief['scenario']['name']} ({brief['scenario']['assumptions']}).\n"
        f"Impact: {brief['impact']}.\n"
        f"Corridor risk snapshot: {brief['corridor_risk']}.\n"
        f"Recommended actions: {brief['recommended_actions'][:3]}.\n"
        f"SPR: {brief['spr']}."
    )
    text = await complete(system, prompt, max_tokens=380)
    if text:
        brief["ai_narrative"] = text
    return brief


def build_brief(impact: ScenarioImpact, plan: ProcurementPlan, spr: dict,
                corridor_scores: dict[str, float]) -> dict:
    top = plan.options[0] if plan.options else None
    headline = (
        f"{impact.scenario_name}: SPR cover falls to {impact.spr_days_after:.1f} days; "
        f"diesel +₹{impact.fuel_price_delta_inr:.1f}/L exposure. "
        + (f"Recommend diverting to {top.source} via {top.route} "
           f"(+${top.premium_usd_bbl}/bbl, ETA {top.eta_days}d)." if top else "")
    )
    return {
        "title": "SETU Executive Brief — Energy Supply Disruption",
        "generated": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "classification": "DECISION SUPPORT — FOR OFFICIAL USE",
        "headline": headline,
        "scenario": {
            "name": impact.scenario_name,
            "assumptions": f"{impact.assumptions.throughput_cut_pct:.0f}% throughput cut, "
                           f"{impact.assumptions.duration_days} days",
        },
        "impact": {
            "SPR cover (days)": f"{impact.spr_days_before:.1f} → {impact.spr_days_after:.1f}",
            "Diesel price exposure": f"+₹{impact.fuel_price_delta_inr:.1f}/L",
            "Refinery run-rate": f"{impact.refinery_runrate_delta_pct:.1f}%",
            "GDP impact": f"{impact.gdp_impact_bps:.1f} bps",
        },
        "recommended_actions": [
            f"#{o.rank} {o.source} via {o.route} — +${o.premium_usd_bbl}/bbl, "
            f"ETA {o.eta_days}d, feasibility {o.feasibility*100:.0f}%"
            for o in plan.options[:4]
        ],
        "spr": {
            "recommendation": spr["recommendation"],
            "total_draw_kbd": spr["total_draw_kbd"],
            "min_spr_days_left": spr["min_spr_days_left"],
            "bridged": spr["bridged"],
        },
        "corridor_risk": {k: round(v, 1) for k, v in corridor_scores.items()},
        "citations": plan.citations,
    }


def render_pdf(brief: dict) -> bytes:
    """Render the brief to a one-page PDF. Falls back to plain text if reportlab
    is unavailable."""
    try:
        from reportlab.lib import colors
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
        from reportlab.lib.units import mm
        from reportlab.platypus import (
            Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle,
        )
    except Exception:
        return _render_text(brief).encode()

    buf = io.BytesIO()
    doc = SimpleDocTemplate(buf, pagesize=A4, topMargin=18 * mm, bottomMargin=16 * mm,
                            leftMargin=18 * mm, rightMargin=18 * mm)
    ss = getSampleStyleSheet()
    navy = colors.HexColor("#0F1629")
    accent = colors.HexColor("#C2410C")
    h = ParagraphStyle("h", parent=ss["Title"], textColor=navy, fontSize=16, spaceAfter=2)
    sub = ParagraphStyle("sub", parent=ss["Normal"], textColor=colors.HexColor("#64748B"), fontSize=8)
    body = ParagraphStyle("b", parent=ss["Normal"], fontSize=9.5, leading=13)
    hl = ParagraphStyle("hl", parent=ss["Normal"], fontSize=11, leading=15,
                        textColor=navy, backColor=colors.HexColor("#FEF3C7"),
                        borderPadding=6, spaceBefore=4, spaceAfter=6)
    sect = ParagraphStyle("s", parent=ss["Heading2"], textColor=accent, fontSize=10.5, spaceBefore=8)

    story = []
    story.append(Paragraph(brief["title"], h))
    story.append(Paragraph(f"{brief['classification']} · {brief['generated']}", sub))
    story.append(Spacer(1, 6))
    story.append(Paragraph(brief["headline"], hl))

    if brief.get("ai_narrative"):
        story.append(Paragraph("Analyst Narrative (AI-authored)", sect))
        story.append(Paragraph(brief["ai_narrative"], body))

    story.append(Paragraph("Scenario", sect))
    story.append(Paragraph(f"{brief['scenario']['name']} — {brief['scenario']['assumptions']}", body))

    story.append(Paragraph("Modelled Impact", sect))
    rows = [[k, v] for k, v in brief["impact"].items()]
    t = Table(rows, colWidths=[70 * mm, 90 * mm])
    t.setStyle(TableStyle([
        ("FONTSIZE", (0, 0), (-1, -1), 9.5),
        ("TEXTCOLOR", (0, 0), (0, -1), colors.HexColor("#475569")),
        ("TEXTCOLOR", (1, 0), (1, -1), navy),
        ("LINEBELOW", (0, 0), (-1, -1), 0.4, colors.HexColor("#E2E8F0")),
        ("BOTTOMPADDING", (0, 0), (-1, -1), 4), ("TOPPADDING", (0, 0), (-1, -1), 4),
    ]))
    story.append(t)

    story.append(Paragraph("Recommended Procurement Actions", sect))
    for a in brief["recommended_actions"]:
        story.append(Paragraph("• " + a, body))

    story.append(Paragraph("Strategic Reserve", sect))
    story.append(Paragraph(brief["spr"]["recommendation"], body))
    story.append(Paragraph(
        f"Total draw {brief['spr']['total_draw_kbd']:,} kbd · "
        f"min reserve {brief['spr']['min_spr_days_left']} days · "
        f"bridged: {'yes' if brief['spr']['bridged'] else 'no'}", body))

    story.append(Paragraph("Sources", sect))
    for c in brief["citations"]:
        story.append(Paragraph("— " + c, sub))

    doc.build(story)
    return buf.getvalue()


def _render_text(brief: dict) -> str:
    lines = [brief["title"], brief["classification"], brief["generated"], "",
             brief["headline"], "", "IMPACT:"]
    lines += [f"  {k}: {v}" for k, v in brief["impact"].items()]
    lines += ["", "ACTIONS:"] + [f"  {a}" for a in brief["recommended_actions"]]
    lines += ["", "SPR: " + brief["spr"]["recommendation"]]
    return "\n".join(lines)
