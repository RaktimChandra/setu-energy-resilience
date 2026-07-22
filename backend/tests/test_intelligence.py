"""Unit tests for SETU's decision engines. Run: pytest -q (from backend/)."""
import os
os.environ.setdefault("SETU_DATA_DIR",
    os.path.join(os.path.dirname(__file__), "..", "..", "data"))

from app.agents import risk, scenario, procurement, spr, backtest, reporting
from app.core import ledger
from app.models.schemas import ScenarioAssumptions


def _shock_signals():
    return {
        "hormuz": {"price_vol_pct": 8.0, "event_tone": -6.5, "event_count": 9,
                   "sanctions_flags": 2, "ais_anomalies": 3},
        "bab_el_mandeb": {"price_vol_pct": 4.8, "event_count": 5},
        "malacca": {"price_vol_pct": 2.4}, "cape": {"price_vol_pct": 1.6},
    }


def test_risk_ordering_and_bounds():
    ranked = {r.id: r for r in risk.score_all(_shock_signals())}
    assert ranked["hormuz"].score > ranked["cape"].score
    assert ranked["hormuz"].level == "critical"
    for r in ranked.values():
        assert 0 <= r.score <= 100
        assert r.drivers  # every score is explainable


def test_risk_drivers_sum_is_transparent():
    r = risk.score_all(_shock_signals())["hormuz"] if False else \
        {x.id: x for x in risk.score_all(_shock_signals())}["hormuz"]
    assert abs(sum(d.contribution for d in r.drivers) - r.score) < 0.05


def test_scenario_monotonic_sensitivity():
    a = scenario.simulate("hormuz_closure", ScenarioAssumptions(throughput_cut_pct=20, duration_days=21))
    b = scenario.simulate("hormuz_closure", ScenarioAssumptions(throughput_cut_pct=50, duration_days=21))
    assert b.spr_days_after < a.spr_days_after
    assert b.fuel_price_delta_inr > a.fuel_price_delta_inr


def test_procurement_avoids_stressed_corridor():
    imp = scenario.simulate("hormuz_closure", ScenarioAssumptions(throughput_cut_pct=60, duration_days=30))
    scores = {r.id: r.score for r in risk.score_all(_shock_signals())}
    plan = procurement.build_plan(imp, scores)
    assert plan.options and plan.options[0].rank == 1
    # the Hormuz-routed option should not rank first under Hormuz stress
    assert "Hormuz" not in plan.options[0].route


def test_spr_optimizer_shapes_schedule():
    imp = scenario.simulate("hormuz_closure", ScenarioAssumptions(throughput_cut_pct=45, duration_days=25))
    scores = {r.id: r.score for r in risk.score_all(_shock_signals())}
    plan = procurement.build_plan(imp, scores)
    out = spr.optimize_drawdown(imp, plan)
    assert out["schedule"] and "recommendation" in out
    assert out["min_spr_days_left"] <= imp.spr_days_before


def test_backtest_lead_time_positive():
    r = backtest.run("hormuz_2025")
    assert r["lead_days"] is not None and r["lead_days"] >= 1
    assert r["alert_date"] and r["shock_date"]


def test_brief_pdf_is_valid():
    imp = scenario.simulate("hormuz_closure", ScenarioAssumptions())
    scores = {r.id: r.score for r in risk.score_all(_shock_signals())}
    plan = procurement.build_plan(imp, scores)
    out = spr.optimize_drawdown(imp, plan)
    pdf = reporting.render_pdf(reporting.build_brief(imp, plan, out, scores))
    assert pdf[:4] == b"%PDF"


def test_ledger_detects_tampering(tmp_path, monkeypatch):
    lp = tmp_path / "ledger.jsonl"
    monkeypatch.setattr(ledger, "_LEDGER_PATH", lp)
    ledger.append("a", "one", {"x": 1})
    ledger.append("b", "two", {"x": 2})
    assert ledger.verify()["valid"] is True
    txt = lp.read_text().splitlines()
    txt[0] = txt[0].replace("one", "ONE")
    lp.write_text("\n".join(txt) + "\n")
    assert ledger.verify()["valid"] is False
