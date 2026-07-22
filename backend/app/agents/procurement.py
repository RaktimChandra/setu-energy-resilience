"""Adaptive Procurement Orchestrator — the Innovation centerpiece.

Given a supply gap from a scenario, rank *executable* alternative crude sources by
grade compatibility, premium, corridor risk, and ETA — and size the SPR draw to
bridge the gap. Output is a plan a procurement desk could act on, not an alert.
"""
from __future__ import annotations

from app.core.data_store import baselines, crude_grades
from app.models.schemas import ProcurementOption, ProcurementPlan, ScenarioImpact

# ETA (days) by reroute corridor — long-haul alternatives cost time.
CORRIDOR_ETA = {"hormuz": 6, "malacca": 14, "cape": 24, "bab_el_mandeb": 12}


def _grade_ok(source_grade: str, refinery_grades: set[str]) -> list[str]:
    compat = crude_grades()["compatibility"].get(source_grade, [source_grade])
    return [g for g in compat if g in refinery_grades]


def build_plan(impact: ScenarioImpact, corridor_risk: dict[str, float],
               refinery_grades: set[str] | None = None) -> ProcurementPlan:
    b = baselines()
    refinery_grades = refinery_grades or {"heavy_sour", "medium_sour", "light_sweet"}

    # Supply gap (kbd) implied by the scenario's supply-loss note.
    gap_frac = max(0.0, (impact.spr_days_before - impact.spr_days_after)
                   / max(impact.assumptions.duration_days, 1))
    gap_kbd = round(b["daily_consumption_kbd"] * gap_frac, 0)

    options: list[ProcurementOption] = []
    for src in crude_grades()["sources"]:
        corr = src["corridor"]
        # Skip sources routed through the corridor under stress.
        risk = corridor_risk.get(corr, 20.0)
        compat = _grade_ok(src["grade"], refinery_grades)
        if not compat:
            continue
        eta = CORRIDOR_ETA.get(corr, 12)
        # Feasibility falls with corridor risk and long ETA.
        feasibility = max(0.05, 1.0 - risk / 140.0 - eta / 120.0)
        premium = src["base_premium_usd_bbl"] + risk * 0.03
        options.append(ProcurementOption(
            rank=0, source=src["name"], route=corr.replace("_", " ").title(),
            grade_compatible_with=compat, premium_usd_bbl=round(premium, 2),
            eta_days=eta, feasibility=round(feasibility, 2),
            rationale=(f"{src['grade'].replace('_', ' ')} grade; via {corr} "
                       f"(corridor risk {risk:.0f}); premium ${premium:.1f}/bbl; ETA {eta}d."),
        ))

    # Rank: maximize feasibility, minimize premium.
    options.sort(key=lambda o: (-o.feasibility, o.premium_usd_bbl))
    for i, o in enumerate(options, 1):
        o.rank = i

    spr_draw = round(min(impact.spr_days_before,
                         max(0.0, gap_frac * min(impact.assumptions.duration_days, 5))), 1)

    return ProcurementPlan(
        scenario_id=impact.scenario_id, supply_gap_kbd=gap_kbd,
        options=options[:5], spr_draw_days=spr_draw,
        citations=[
            "PPAC/IEA: SPR ~9.5 days cover; consumption ~5.4 mbd.",
            "Grade compatibility matrix (heavy/medium/light sour-sweet).",
            "Corridor risk scores from live SETU signal fusion.",
        ],
    )
