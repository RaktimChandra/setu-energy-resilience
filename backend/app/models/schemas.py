"""Pydantic response/request contracts. Every number the UI shows is typed here."""
from __future__ import annotations

from pydantic import BaseModel, Field


class RiskDriver(BaseModel):
    label: str
    contribution: float = Field(..., description="Points added to the corridor score")
    detail: str = ""


class CorridorRisk(BaseModel):
    id: str
    name: str
    score: float = Field(..., ge=0, le=100)
    level: str  # nominal | watch | critical
    drivers: list[RiskDriver] = []
    confidence: float = Field(0.7, ge=0, le=1)
    india_import_share: float = Field(..., description="Share of India crude imports via corridor")


class PricePoint(BaseModel):
    symbol: str
    label: str
    price: float
    change_pct: float
    ts: str


class Refinery(BaseModel):
    id: str
    name: str
    operator: str
    lat: float
    lon: float
    capacity_kbd: float
    grades: list[str] = []


class ScenarioAssumptions(BaseModel):
    throughput_cut_pct: float = Field(30, ge=0, le=100)
    duration_days: int = Field(21, ge=1, le=180)


class ScenarioRequest(BaseModel):
    scenario_id: str
    assumptions: ScenarioAssumptions = ScenarioAssumptions()


class ScenarioImpact(BaseModel):
    scenario_id: str
    scenario_name: str
    spr_days_before: float
    spr_days_after: float
    fuel_price_delta_inr: float
    refinery_runrate_delta_pct: float
    gdp_impact_bps: float
    assumptions: ScenarioAssumptions
    notes: list[str] = []


class ProcurementOption(BaseModel):
    rank: int
    source: str
    route: str
    grade_compatible_with: list[str]
    premium_usd_bbl: float
    eta_days: int
    feasibility: float = Field(..., ge=0, le=1)
    rationale: str


class ProcurementPlan(BaseModel):
    scenario_id: str
    supply_gap_kbd: float
    options: list[ProcurementOption]
    spr_draw_days: float
    citations: list[str] = []
