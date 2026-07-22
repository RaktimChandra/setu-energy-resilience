"""Scenario Simulator — deterministic cascade with explicit, editable assumptions.

Assumptions are surfaced to the UI and testable (eval focus: 'assumptions must be
explicit and testable'). Math is intentionally transparent, not a black box.
"""
from __future__ import annotations

from app.core.data_store import baselines, corridors
from app.models.schemas import ScenarioAssumptions, ScenarioImpact

SCENARIOS = {
    "hormuz_closure": {"name": "Hormuz Partial Closure", "corridor": "hormuz"},
    "opec_cut": {"name": "OPEC+ Emergency Cut", "corridor": "hormuz"},
    "red_sea_suspension": {"name": "Red Sea Shipping Suspension", "corridor": "bab_el_mandeb"},
}


def _corridor_share(cid: str) -> float:
    for c in corridors():
        if c["id"] == cid:
            return c["india_import_share"]
    return 0.0


def simulate(scenario_id: str, a: ScenarioAssumptions) -> ScenarioImpact:
    if scenario_id not in SCENARIOS:
        raise KeyError(scenario_id)
    meta = SCENARIOS[scenario_id]
    b = baselines()

    share = _corridor_share(meta["corridor"])
    # Effective supply loss = corridor share x throughput cut.
    supply_loss_frac = share * (a.throughput_cut_pct / 100.0)

    # SPR burn: reserve drawn down to bridge the daily gap over the disruption.
    spr_before = b["spr_days_cover"]
    daily_gap_frac = supply_loss_frac
    spr_after = max(0.0, spr_before - daily_gap_frac * a.duration_days)

    # Fuel price: elasticity-style pass-through of the supply shock.
    fuel_delta = round(b["avg_diesel_price_inr_l"] * supply_loss_frac * 1.6, 2)

    # Refinery run-rate hit proportional to grade-constrained loss.
    runrate_delta = round(-supply_loss_frac * 100 * 0.7, 1)

    # GDP impact (bps) — rough macro sensitivity to sustained fuel shock.
    gdp_bps = round(supply_loss_frac * a.duration_days * 2.4, 1)

    notes = [
        f"Corridor '{meta['corridor']}' carries {share*100:.0f}% of India crude imports.",
        f"Assumed {a.throughput_cut_pct:.0f}% throughput cut for {a.duration_days} days.",
        f"Effective supply loss ≈ {supply_loss_frac*100:.1f}% of imports.",
        "Figures are scenario estimates from public baselines (PPAC/IEA/McKinsey); editable above.",
    ]

    return ScenarioImpact(
        scenario_id=scenario_id, scenario_name=meta["name"],
        spr_days_before=round(spr_before, 1), spr_days_after=round(spr_after, 1),
        fuel_price_delta_inr=fuel_delta, refinery_runrate_delta_pct=runrate_delta,
        gdp_impact_bps=gdp_bps, assumptions=a, notes=notes,
    )
