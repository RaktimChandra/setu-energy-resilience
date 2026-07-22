import { useEffect, useMemo, useState } from "react";
import { motion, AnimatePresence } from "framer-motion";
import {
  Activity, Anchor, Radio, ShieldAlert, TrendingUp, Gauge, ArrowRight,
  FileDown, Link2, X, CheckCircle2,
} from "lucide-react";
import { api, type ScenarioImpact, type ProcurementPlan, type LedgerBlock } from "./api";
import { useTwin } from "./useTwin";
import TwinMap from "./components/TwinMap";
import Backtest from "./components/Backtest";

const LEVEL_COLOR: Record<string, string> = { nominal: "#10B981", watch: "#F59E0B", critical: "#EF4444" };

function StatusStrip({ prices, connected }: { prices: any[]; connected: boolean }) {
  return (
    <div className="flex items-center justify-between border-b border-hair bg-surface px-5 py-2 text-xs">
      <div className="flex items-center gap-2 font-semibold tracking-wide text-slate-200">
        <span className="grid h-6 w-6 place-items-center rounded bg-emerald-500/10 text-emerald-400"><Anchor size={14} /></span>
        SETU<span className="font-normal text-slate-500">· Energy Resilience Command</span>
      </div>
      <div className="flex items-center gap-6 font-mono tabular">
        {prices?.map((p) => (
          <div key={p.symbol} className="flex items-center gap-2">
            <span className="text-slate-500">{p.label}</span>
            <span className="text-slate-100">${p.price.toFixed(2)}</span>
            <span className={p.change_pct >= 0 ? "text-emerald-400" : "text-red-400"}>
              {p.change_pct >= 0 ? "▲" : "▼"} {Math.abs(p.change_pct).toFixed(2)}%
            </span>
          </div>
        ))}
        <div className="flex items-center gap-1.5 text-slate-400">
          <Radio size={12} className={connected ? "text-emerald-400" : "text-amber-400"} />
          {connected ? "LIVE · WS" : "POLLING"}
        </div>
      </div>
    </div>
  );
}

function CorridorCard({ c, active, onClick }: { c: any; active: boolean; onClick: () => void }) {
  const color = LEVEL_COLOR[c.level];
  return (
    <motion.button layout onClick={onClick} whileHover={{ x: 3 }}
      className={`w-full rounded-lg border p-3 text-left transition-colors ${active ? "border-slate-500 bg-panel" : "border-hair bg-surface hover:border-slate-600"}`}>
      <div className="flex items-center justify-between">
        <span className="text-sm font-medium text-slate-200">{c.name}</span>
        <span className="rounded px-1.5 py-0.5 text-[10px] font-semibold uppercase tracking-wider" style={{ color, background: `${color}1a` }}>{c.level}</span>
      </div>
      <div className="mt-2 flex items-end gap-2">
        <span className="font-mono text-2xl font-semibold tabular" style={{ color }}>{c.score.toFixed(0)}</span>
        <span className="mb-1 text-[11px] text-slate-500">risk index</span>
        <span className="mb-1 ml-auto text-[11px] text-slate-500">{(c.india_import_share * 100).toFixed(0)}% of imports</span>
      </div>
      <div className="mt-2 h-1.5 w-full overflow-hidden rounded-full bg-hair">
        <motion.div className="h-full rounded-full" style={{ background: color }} initial={{ width: 0 }} animate={{ width: `${c.score}%` }} transition={{ duration: 0.6 }} />
      </div>
    </motion.button>
  );
}

function Metric({ label, value, unit, accent }: { label: string; value: string; unit?: string; accent?: string }) {
  return (
    <div className="rounded-lg border border-hair bg-surface p-3">
      <div className="text-[11px] uppercase tracking-wider text-slate-500">{label}</div>
      <div className="mt-1 font-mono text-xl font-semibold tabular" style={{ color: accent ?? "#E2E8F0" }}>
        {value}<span className="ml-1 text-xs font-normal text-slate-500">{unit}</span>
      </div>
    </div>
  );
}

function LedgerDrawer({ onClose }: { onClose: () => void }) {
  const [data, setData] = useState<{ chain: LedgerBlock[]; integrity: { valid: boolean; blocks: number } } | null>(null);
  useEffect(() => { api.ledger().then(setData).catch(() => setData(null)); }, []);
  return (
    <motion.div initial={{ x: 400 }} animate={{ x: 0 }} exit={{ x: 400 }}
      className="absolute right-0 top-0 z-20 flex h-full w-[380px] flex-col border-l border-hair bg-surface shadow-2xl">
      <div className="flex items-center justify-between border-b border-hair p-4">
        <span className="flex items-center gap-2 text-sm font-semibold text-slate-200"><Link2 size={14} /> Decision Ledger</span>
        <button onClick={onClose} className="text-slate-500 hover:text-slate-200"><X size={16} /></button>
      </div>
      <div className="flex items-center gap-2 border-b border-hair px-4 py-2 text-xs">
        {data?.integrity.valid ? (
          <span className="flex items-center gap-1.5 text-emerald-400"><CheckCircle2 size={13} /> Chain verified · {data.integrity.blocks} blocks · tamper-evident</span>
        ) : <span className="text-slate-500">loading chain…</span>}
      </div>
      <div className="flex-1 space-y-2 overflow-y-auto p-3">
        {data?.chain.slice().reverse().map((b) => (
          <div key={b.hash} className="rounded-lg border border-hair bg-panel p-2.5">
            <div className="flex items-center justify-between">
              <span className="text-[11px] font-semibold uppercase tracking-wider text-amber-400">{b.type.replace("_", " ")}</span>
              <span className="font-mono text-[10px] text-slate-600">{b.hash.slice(0, 10)}…</span>
            </div>
            <div className="mt-1 text-xs text-slate-300">{b.summary}</div>
          </div>
        ))}
        {data && data.chain.length === 0 && <div className="p-4 text-center text-xs text-slate-600">No decisions logged yet.</div>}
      </div>
    </motion.div>
  );
}

export default function App() {
  const twin = useTwin();
  const [selected, setSelected] = useState<string | null>(null);
  const [impact, setImpact] = useState<ScenarioImpact | null>(null);
  const [plan, setPlan] = useState<ProcurementPlan | null>(null);
  const [activeScenario, setActiveScenario] = useState("hormuz_closure");
  const [cut, setCut] = useState(30);
  const [days, setDays] = useState(21);
  const [running, setRunning] = useState(false);
  const [ledgerOpen, setLedgerOpen] = useState(false);
  const [backtestOpen, setBacktestOpen] = useState(false);

  const corridors = twin.corridors;
  const active = corridors.find((c) => c.id === selected) ?? corridors[0];
  const scores = useMemo(() => Object.fromEntries(corridors.map((c) => [c.id, { score: c.score, level: c.level }])), [corridors]);

  async function runScenario(scenarioId: string) {
    setRunning(true); setActiveScenario(scenarioId);
    try {
      const [imp, pl] = await Promise.all([api.runScenario(scenarioId, cut, days), api.plan(scenarioId, cut, days)]);
      setImpact(imp); setPlan(pl);
    } finally { setRunning(false); }
  }

  async function exportBrief() {
    const r = await fetch(api.briefUrl, {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ scenario_id: activeScenario, assumptions: { throughput_cut_pct: cut, duration_days: days } }),
    });
    const blob = await r.blob();
    window.open(URL.createObjectURL(blob), "_blank");
  }

  return (
    <div className="flex h-screen flex-col bg-base">
      <StatusStrip prices={twin.prices} connected={twin.connected} />
      <div className="relative grid flex-1 grid-cols-[320px_1fr_380px] overflow-hidden">
        {/* Left rail */}
        <aside className="flex flex-col gap-3 overflow-y-auto border-r border-hair p-4">
          <div className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400"><Activity size={13} /> Import Corridors</div>
          {corridors.length === 0 && <div className="text-xs text-slate-600">connecting to feed…</div>}
          {corridors.map((c) => <CorridorCard key={c.id} c={c} active={active?.id === c.id} onClick={() => setSelected(c.id)} />)}
          <div className="mt-auto flex flex-col gap-2">
            <button onClick={() => setBacktestOpen(true)} className="flex items-center justify-center gap-2 rounded-lg border border-emerald-500/30 bg-emerald-500/10 py-2 text-xs font-medium text-emerald-300 hover:border-emerald-500/60">
              <Activity size={13} /> Backtest — 2025 Hormuz shock
            </button>
            <button onClick={() => setLedgerOpen(true)} className="flex items-center justify-center gap-2 rounded-lg border border-hair bg-surface py-2 text-xs text-slate-300 hover:border-slate-500">
              <Link2 size={13} /> Decision Ledger
            </button>
          </div>
        </aside>

        {/* Center — live twin map + scenario controls */}
        <main className="flex flex-col overflow-hidden p-4">
          <div className="mb-3 flex items-center justify-between px-1">
            <div>
              <h1 className="text-lg font-semibold text-slate-100">Digital Twin — India Crude Supply Network</h1>
              <p className="text-xs text-slate-500">Live tankers, chokepoint risk & shipping corridors → refineries.</p>
            </div>
            <span className="flex items-center gap-1.5 rounded border border-hair px-2 py-1 text-[11px] text-slate-400">
              <span className={`h-1.5 w-1.5 rounded-full ${twin.connected ? "animate-pulse bg-emerald-400" : "bg-amber-400"}`} /> {twin.tankers.length} tankers tracked
            </span>
          </div>

          <div className="relative flex-1 overflow-hidden rounded-xl border border-hair">
            <TwinMap tankers={twin.tankers} scores={scores} />
          </div>

          {/* Scenario trigger bar */}
          <div className="mt-4 rounded-xl border border-hair bg-panel p-4">
            <div className="mb-3 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400"><ShieldAlert size={13} /> Scenario Simulator</div>
            <div className="flex flex-wrap items-center gap-4">
              <label className="flex items-center gap-2 text-xs text-slate-400">Throughput cut
                <input type="range" min={0} max={100} value={cut} onChange={(e) => setCut(+e.target.value)} />
                <span className="w-10 font-mono text-slate-200">{cut}%</span></label>
              <label className="flex items-center gap-2 text-xs text-slate-400">Duration
                <input type="range" min={1} max={90} value={days} onChange={(e) => setDays(+e.target.value)} />
                <span className="w-12 font-mono text-slate-200">{days}d</span></label>
              <div className="ml-auto flex gap-2">
                <button onClick={() => runScenario("hormuz_closure")} disabled={running} className="rounded-lg bg-red-500/90 px-3 py-1.5 text-xs font-semibold text-white hover:bg-red-500 disabled:opacity-50">Hormuz closure</button>
                <button onClick={() => runScenario("red_sea_suspension")} disabled={running} className="rounded-lg bg-amber-500/90 px-3 py-1.5 text-xs font-semibold text-white hover:bg-amber-500 disabled:opacity-50">Red Sea suspension</button>
                <button onClick={() => runScenario("opec_cut")} disabled={running} className="rounded-lg border border-hair px-3 py-1.5 text-xs font-semibold text-slate-200 hover:border-slate-500">OPEC+ cut</button>
              </div>
            </div>
          </div>
        </main>

        {/* Right — impact + procurement */}
        <aside className="flex flex-col gap-4 overflow-y-auto border-l border-hair p-4">
          <AnimatePresence mode="wait">
            {impact ? (
              <motion.div key={impact.scenario_id + cut + days} initial={{ opacity: 0, y: 8 }} animate={{ opacity: 1, y: 0 }} className="flex flex-col gap-3">
                <div className="flex items-center justify-between">
                  <span className="flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400"><TrendingUp size={13} /> {impact.scenario_name}</span>
                  <button onClick={exportBrief} className="flex items-center gap-1 rounded border border-hair px-2 py-1 text-[11px] text-slate-300 hover:border-slate-500"><FileDown size={12} /> Brief</button>
                </div>
                <div className="grid grid-cols-2 gap-2">
                  <Metric label="SPR cover" value={impact.spr_days_after.toFixed(1)} unit="days" accent={impact.spr_days_after < 7 ? "#EF4444" : "#F59E0B"} />
                  <Metric label="Diesel" value={`+₹${impact.fuel_price_delta_inr.toFixed(1)}`} unit="/L" accent="#F59E0B" />
                  <Metric label="Refinery runrate" value={`${impact.refinery_runrate_delta_pct.toFixed(1)}`} unit="%" accent="#EF4444" />
                  <Metric label="GDP impact" value={`${impact.gdp_impact_bps.toFixed(1)}`} unit="bps" accent="#F59E0B" />
                </div>
                <div className="rounded-lg border border-hair bg-surface p-3 text-[11px] leading-relaxed text-slate-500">
                  {impact.notes.map((n, i) => <div key={i}>• {n}</div>)}
                </div>
                {plan && (
                  <>
                    <div className="mt-1 flex items-center gap-2 text-xs font-semibold uppercase tracking-wider text-slate-400"><Gauge size={13} /> Procurement Orchestrator</div>
                    <div className="rounded-lg border border-hair bg-surface p-2 text-[11px] text-slate-400">
                      Supply gap <span className="font-mono text-slate-200">{plan.supply_gap_kbd.toLocaleString()} kbd</span> · SPR draw <span className="font-mono text-slate-200">{plan.spr_draw_days} d</span>
                    </div>
                    {plan.options.map((o) => (
                      <motion.div key={o.rank} initial={{ opacity: 0, x: 8 }} animate={{ opacity: 1, x: 0 }} transition={{ delay: o.rank * 0.05 }} className="rounded-lg border border-hair bg-surface p-3">
                        <div className="flex items-center justify-between">
                          <span className="text-sm font-medium text-slate-200"><span className="mr-1.5 font-mono text-slate-500">#{o.rank}</span>{o.source}</span>
                          <span className="flex items-center gap-1 text-[11px] text-slate-500">{o.route} <ArrowRight size={11} /></span>
                        </div>
                        <div className="mt-1 flex gap-3 font-mono text-[11px] text-slate-400">
                          <span>${o.premium_usd_bbl}/bbl</span><span>ETA {o.eta_days}d</span><span className="text-emerald-400">feas {(o.feasibility * 100).toFixed(0)}%</span>
                        </div>
                      </motion.div>
                    ))}
                  </>
                )}
              </motion.div>
            ) : (
              <motion.div key="empty" initial={{ opacity: 0 }} animate={{ opacity: 1 }} className="grid flex-1 place-items-center text-center text-xs text-slate-600">
                <div><ShieldAlert className="mx-auto mb-2" size={28} />Trigger a scenario to model<br />cascading impact + response plan.</div>
              </motion.div>
            )}
          </AnimatePresence>
        </aside>

        <AnimatePresence>{ledgerOpen && <LedgerDrawer onClose={() => setLedgerOpen(false)} />}</AnimatePresence>
        <AnimatePresence>{backtestOpen && <Backtest onClose={() => setBacktestOpen(false)} />}</AnimatePresence>
      </div>
    </div>
  );
}
