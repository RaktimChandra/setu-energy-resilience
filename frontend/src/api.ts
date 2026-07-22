// Typed API client for the SETU backend.

export interface RiskDriver { label: string; contribution: number; detail: string; }
export interface CorridorRisk {
  id: string; name: string; score: number; level: "nominal" | "watch" | "critical";
  drivers: RiskDriver[]; confidence: number; india_import_share: number;
}
export interface PricePoint { symbol: string; label: string; price: number; change_pct: number; ts: string; }
export interface Refinery { id: string; name: string; operator: string; lat: number; lon: number; capacity_kbd: number; grades: string[]; }
export interface ScenarioMeta { id: string; name: string; }
export interface ScenarioImpact {
  scenario_id: string; scenario_name: string; spr_days_before: number; spr_days_after: number;
  fuel_price_delta_inr: number; refinery_runrate_delta_pct: number; gdp_impact_bps: number;
  assumptions: { throughput_cut_pct: number; duration_days: number }; notes: string[];
}
export interface ProcurementOption {
  rank: number; source: string; route: string; grade_compatible_with: string[];
  premium_usd_bbl: number; eta_days: number; feasibility: number; rationale: string;
}
export interface ProcurementPlan {
  scenario_id: string; supply_gap_kbd: number; options: ProcurementOption[];
  spr_draw_days: number; citations: string[];
}

async function j<T>(url: string, init?: RequestInit): Promise<T> {
  const r = await fetch(url, { headers: { "Content-Type": "application/json" }, ...init });
  if (!r.ok) throw new Error(`${url} -> ${r.status}`);
  return r.json() as Promise<T>;
}

export interface Tanker { id: string; corridor: string; lat: number; lon: number; type: string; laden: boolean; heading: number; }
export interface CorridorGeo {
  id: string; name: string; india_import_share: number; chokepoint: [number, number];
  polygon: [number, number][]; base_risk: number; description: string; score: number; level: string;
}
export interface TwinData { corridors: CorridorGeo[]; tankers: Tanker[]; refineries: Refinery[]; meta: Record<string, unknown>; }
export interface LedgerBlock { ts: number; type: string; summary: string; payload: Record<string, unknown>; prev: string; hash: string; }
export interface BacktestPoint { date: string; brent: number; score: number; level: string; is_shock: boolean; crossed: boolean; }
export interface BacktestResult {
  id: string; title: string; threshold: number; series: BacktestPoint[];
  alert_date: string | null; shock_date: string | null; lead_days: number | null;
  headline: string; source_note: string;
}

export const api = {
  health: () => j<{ status: string; demo_mode: boolean; redis: boolean }>("/health"),
  prices: () => j<PricePoint[]>("/api/prices"),
  corridors: () => j<CorridorRisk[]>("/api/corridors"),
  twin: () => j<TwinData>("/api/twin"),
  backtest: () => j<BacktestResult>("/api/backtest"),
  ledger: () => j<{ chain: LedgerBlock[]; integrity: { valid: boolean; blocks: number } }>("/api/ledger"),
  briefUrl: "/api/brief",
  refineries: () => j<Refinery[]>("/api/refineries"),
  scenarios: () => j<ScenarioMeta[]>("/api/scenarios"),
  runScenario: (scenario_id: string, throughput_cut_pct: number, duration_days: number) =>
    j<ScenarioImpact>("/api/scenario", {
      method: "POST",
      body: JSON.stringify({ scenario_id, assumptions: { throughput_cut_pct, duration_days } }),
    }),
  plan: (scenario_id: string, throughput_cut_pct: number, duration_days: number) =>
    j<ProcurementPlan>("/api/scenario/plan", {
      method: "POST",
      body: JSON.stringify({ scenario_id, assumptions: { throughput_cut_pct, duration_days } }),
    }),
};
