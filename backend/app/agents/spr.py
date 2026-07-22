"""Strategic Petroleum Reserve (SPR) drawdown optimizer.

Given a scenario's supply gap and the ramp time of the chosen procurement
alternatives, compute a day-by-day SPR drawdown schedule that bridges the gap
without exhausting the reserve — the decision-support a policymaker needs under
time pressure.
"""
from __future__ import annotations

from app.core.data_store import baselines
from app.models.schemas import ProcurementPlan, ScenarioImpact


def optimize_drawdown(impact: ScenarioImpact, plan: ProcurementPlan) -> dict:
    b = baselines()
    spr_days = b["spr_days_cover"]
    consumption = b["daily_consumption_kbd"]

    # Daily supply gap (kbd) sustained over the disruption.
    gap_kbd = plan.supply_gap_kbd
    duration = impact.assumptions.duration_days

    # Fastest viable alternative ramp = min ETA among top options.
    ramp_days = min((o.eta_days for o in plan.options[:3]), default=14)

    schedule = []
    remaining_spr_kbd = spr_days * consumption
    replaced = 0.0
    for day in range(1, duration + 1):
        # Alternatives come online linearly after their ETA.
        alt_online = min(1.0, max(0.0, (day - ramp_days) / max(ramp_days, 1)))
        residual_gap = gap_kbd * (1 - alt_online)
        draw = min(residual_gap, remaining_spr_kbd)
        remaining_spr_kbd -= draw
        replaced += (gap_kbd - residual_gap)
        schedule.append({
            "day": day,
            "draw_kbd": round(draw, 0),
            "alt_coverage_pct": round(alt_online * 100, 0),
            "spr_days_left": round(remaining_spr_kbd / consumption, 2),
        })
        if remaining_spr_kbd <= 0:
            break

    exhausted_day = next((s["day"] for s in schedule if s["spr_days_left"] <= 0), None)
    bridged = exhausted_day is None
    return {
        "ramp_days": ramp_days,
        "total_draw_kbd": round(sum(s["draw_kbd"] for s in schedule), 0),
        "min_spr_days_left": round(min(s["spr_days_left"] for s in schedule), 2),
        "bridged": bridged,
        "exhausted_on_day": exhausted_day,
        "schedule": schedule,
        "recommendation": (
            "SPR + fastest alternatives bridge the disruption without exhaustion."
            if bridged else
            f"SPR alone insufficient beyond day {exhausted_day}; accelerate alternatives or demand-manage."
        ),
    }
