import { useQuery } from "@tanstack/react-query";
import { motion } from "framer-motion";
import { X, Rewind, TrendingUp } from "lucide-react";
import { api } from "../api";

const W = 660, H = 280, PAD = 40;

export default function Backtest({ onClose }: { onClose: () => void }) {
  const { data } = useQuery({ queryKey: ["backtest"], queryFn: () => api.backtest() });

  const series = data?.series ?? [];
  const n = series.length;
  const scoreY = (s: number) => H - PAD - (s / 100) * (H - 2 * PAD);
  const x = (i: number) => PAD + (i / Math.max(1, n - 1)) * (W - 2 * PAD);
  const brents = series.map((p) => p.brent);
  const bMin = Math.min(...brents, 0), bMax = Math.max(...brents, 1);
  const brentY = (b: number) => H - PAD - ((b - bMin) / Math.max(1, bMax - bMin)) * (H - 2 * PAD);

  const scorePath = series.map((p, i) => `${i === 0 ? "M" : "L"}${x(i)},${scoreY(p.score)}`).join(" ");
  const brentPath = series.map((p, i) => `${i === 0 ? "M" : "L"}${x(i)},${brentY(p.brent)}`).join(" ");
  const areaPath = n ? `${scorePath} L${x(n - 1)},${H - PAD} L${x(0)},${H - PAD} Z` : "";
  const alertIdx = series.findIndex((p) => p.crossed);
  const shockIdx = series.findIndex((p) => p.is_shock);
  const thY = data ? scoreY(data.threshold) : 0;

  return (
    <div className="absolute inset-0 z-30 grid place-items-center bg-black/60 backdrop-blur-sm">
      <motion.div initial={{ scale: 0.96, opacity: 0 }} animate={{ scale: 1, opacity: 1 }}
        className="w-[720px] rounded-2xl border border-hair bg-surface p-6 shadow-2xl">
        <div className="mb-1 flex items-center justify-between">
          <span className="flex items-center gap-2 text-sm font-semibold text-slate-100">
            <Rewind size={15} /> Backtest — {data?.title ?? "loading…"}
          </span>
          <button onClick={onClose} className="text-slate-500 hover:text-slate-200"><X size={16} /></button>
        </div>

        {data && (
          <div className="mb-3 flex items-center gap-3 rounded-lg border border-emerald-500/30 bg-emerald-500/10 p-3">
            <TrendingUp className="text-emerald-400" size={20} />
            <div>
              <div className="font-mono text-2xl font-semibold text-emerald-400">
                {data.lead_days} days early
              </div>
              <div className="text-xs text-slate-400">{data.headline}</div>
            </div>
          </div>
        )}

        <svg viewBox={`0 0 ${W} ${H}`} className="w-full">
          {/* gridlines */}
          {[0, 25, 50, 75, 100].map((s) => (
            <g key={s}>
              <line x1={PAD} y1={scoreY(s)} x2={W - PAD} y2={scoreY(s)} stroke="#1E293B" strokeWidth={1} />
              <text x={PAD - 6} y={scoreY(s) + 3} textAnchor="end" fontSize={9} fill="#64748B">{s}</text>
            </g>
          ))}
          {/* threshold */}
          {data && (
            <>
              <line x1={PAD} y1={thY} x2={W - PAD} y2={thY} stroke="#F59E0B" strokeWidth={1} strokeDasharray="4 3" />
              <text x={W - PAD} y={thY - 4} textAnchor="end" fontSize={9} fill="#F59E0B">alert {data.threshold}</text>
            </>
          )}
          {/* shock + alert markers */}
          {shockIdx >= 0 && <line x1={x(shockIdx)} y1={PAD} x2={x(shockIdx)} y2={H - PAD} stroke="#EF4444" strokeWidth={1.5} strokeDasharray="2 2" />}
          {alertIdx >= 0 && <line x1={x(alertIdx)} y1={PAD} x2={x(alertIdx)} y2={H - PAD} stroke="#10B981" strokeWidth={1.5} strokeDasharray="2 2" />}
          {shockIdx >= 0 && <text x={x(shockIdx)} y={PAD - 6} textAnchor="middle" fontSize={9} fill="#EF4444">SHOCK</text>}
          {alertIdx >= 0 && <text x={x(alertIdx)} y={PAD - 6} textAnchor="middle" fontSize={9} fill="#10B981">SETU ALERT</text>}
          {/* risk area + line */}
          <path d={areaPath} fill="#F59E0B" opacity={0.10} />
          <motion.path d={scorePath} fill="none" stroke="#F59E0B" strokeWidth={2}
            initial={{ pathLength: 0 }} animate={{ pathLength: 1 }} transition={{ duration: 1.1 }} />
          {/* brent line */}
          <path d={brentPath} fill="none" stroke="#38BDF8" strokeWidth={1.5} opacity={0.8} strokeDasharray="3 2" />
        </svg>

        <div className="mt-2 flex items-center justify-between text-[11px] text-slate-500">
          <span className="flex items-center gap-3">
            <span className="flex items-center gap-1"><span className="h-2 w-3 rounded bg-amber-500" /> SETU risk index</span>
            <span className="flex items-center gap-1"><span className="h-2 w-3 rounded bg-sky-400" /> Brent price</span>
          </span>
          <span>{data?.series[0]?.date} → {data?.series[data.series.length - 1]?.date}</span>
        </div>
        {data?.source_note && <p className="mt-2 text-[10px] leading-relaxed text-slate-600">{data.source_note}</p>}
      </motion.div>
    </div>
  );
}
