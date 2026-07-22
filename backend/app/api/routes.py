"""SETU REST API — signals, corridors, twin, scenarios, procurement, SPR, brief, ledger.

Every route is rate-limited (Redis token bucket) and reads through the cached,
fault-tolerant signal-fusion layer, so a single upstream outage never 500s.
"""
from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response

from app.agents import backtest, procurement, reporting, risk, scenario, signals, spr
from app.core import ledger
from app.core.data_store import corridors as load_corridors
from app.core.data_store import refineries as load_refineries
from app.core.ratelimit import rate_limit_dependency
from app.models.schemas import (
    CorridorRisk,
    PricePoint,
    ProcurementPlan,
    Refinery,
    ScenarioImpact,
    ScenarioRequest,
)

router = APIRouter(dependencies=[Depends(rate_limit_dependency)])


async def _fused(request: Request) -> dict:
    redis = getattr(request.app.state, "redis", None)
    return await signals.gather_signals(redis)


@router.get("/prices", response_model=list[PricePoint], tags=["signals"])
async def get_prices(request: Request):
    return (await _fused(request))["prices"]


@router.get("/corridors", response_model=list[CorridorRisk], tags=["intelligence"])
async def get_corridors(request: Request):
    fused = await _fused(request)
    ranked = risk.score_all(fused["signals"])
    # Log any corridor that has crossed into critical — provenance in the ledger.
    for r in ranked:
        if r.level == "critical":
            ledger.append("risk_alert", f"{r.name} critical ({r.score})",
                          {"corridor": r.id, "score": r.score,
                           "drivers": [d.label for d in r.drivers]})
    return ranked


@router.get("/signals", tags=["signals"])
async def get_signals(request: Request):
    fused = await _fused(request)
    return {"signals": fused["signals"], "meta": fused["meta"]}


@router.get("/refineries", response_model=list[Refinery], tags=["twin"])
async def get_refineries():
    return load_refineries()


@router.get("/twin", tags=["twin"])
async def get_twin(request: Request):
    """Everything the map needs in one call: corridors+risk, tankers, refineries."""
    fused = await _fused(request)
    ranked = {r.id: r for r in risk.score_all(fused["signals"])}
    corr = []
    for c in load_corridors():
        r = ranked.get(c["id"])
        corr.append({**c, "score": r.score if r else c["base_risk"],
                     "level": r.level if r else "nominal"})
    return {"corridors": corr, "tankers": fused["tankers"],
            "refineries": load_refineries(), "meta": fused["meta"]}


@router.get("/scenarios", tags=["scenario"])
async def list_scenarios():
    return [{"id": k, "name": v["name"]} for k, v in scenario.SCENARIOS.items()]


@router.post("/scenario", response_model=ScenarioImpact, tags=["scenario"])
async def run_scenario(req: ScenarioRequest):
    try:
        impact = scenario.simulate(req.scenario_id, req.assumptions)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown scenario: {req.scenario_id}")
    ledger.append("scenario_run", f"{impact.scenario_name} simulated",
                  {"scenario": req.scenario_id, "spr_after": impact.spr_days_after,
                   "assumptions": req.assumptions.model_dump()})
    return impact


async def _plan_bundle(request: Request, req: ScenarioRequest):
    try:
        impact = scenario.simulate(req.scenario_id, req.assumptions)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown scenario: {req.scenario_id}")
    fused = await _fused(request)
    ranked = risk.score_all(fused["signals"])
    corridor_scores = {r.id: r.score for r in ranked}
    plan = procurement.build_plan(impact, corridor_scores)
    spr_plan = spr.optimize_drawdown(impact, plan)
    return impact, plan, spr_plan, corridor_scores


@router.post("/scenario/plan", response_model=ProcurementPlan, tags=["scenario"])
async def scenario_plan(req: ScenarioRequest, request: Request):
    _, plan, _, _ = await _plan_bundle(request, req)
    ledger.append("procurement_plan", f"Plan for {req.scenario_id}",
                  {"gap_kbd": plan.supply_gap_kbd,
                   "top": plan.options[0].source if plan.options else None})
    return plan


@router.post("/scenario/spr", tags=["scenario"])
async def scenario_spr(req: ScenarioRequest, request: Request):
    _, _, spr_plan, _ = await _plan_bundle(request, req)
    return spr_plan


@router.post("/brief", tags=["report"])
async def brief(req: ScenarioRequest, request: Request):
    impact, plan, spr_plan, corridor_scores = await _plan_bundle(request, req)
    doc = reporting.build_brief(impact, plan, spr_plan, corridor_scores)
    doc = await reporting.enrich_with_llm(doc)  # AI narrative if configured
    pdf = reporting.render_pdf(doc)
    ledger.append("brief_export", f"Exec brief exported for {impact.scenario_name}",
                  {"scenario": req.scenario_id, "headline": doc["headline"]})
    return Response(content=pdf, media_type="application/pdf",
                    headers={"Content-Disposition": "inline; filename=setu_brief.pdf"})


@router.get("/backtest", tags=["backtest"])
async def get_backtest(name: str = "hormuz_2025"):
    try:
        return backtest.run(name)
    except KeyError:
        raise HTTPException(status_code=404, detail=f"Unknown backtest: {name}")


@router.get("/ledger", tags=["ledger"])
async def get_ledger():
    return {"chain": ledger.read_all()[-50:], "integrity": ledger.verify()}
