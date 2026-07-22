"""Corridor Risk Scoring — transparent, explainable, defensible.

Score = base geopolitical risk + weighted live signals. Every point is
attributable to a named driver so we can defend the number to judges (no
black box on the metric that matters).
"""
from __future__ import annotations

from app.core.data_store import corridors
from app.models.schemas import CorridorRisk, RiskDriver

# Signal weights (points). Tuned to keep the score interpretable on 0-100.
W_PRICE_VOL = 0.9      # per % of Brent daily move
W_EVENT_TONE = 0.6     # per unit of negative GDELT tone near chokepoint
W_EVENT_COUNT = 1.2    # per relevant event cluster
W_SANCTIONS = 8.0      # per active sanctions flag on corridor traffic
W_AIS_ANOMALY = 6.0    # per detected rerouting/loitering anomaly


def _level(score: float) -> str:
    if score >= 70:
        return "critical"
    if score >= 45:
        return "watch"
    return "nominal"


def score_corridor(corridor: dict, signals: dict) -> CorridorRisk:
    """signals: {price_vol_pct, event_tone, event_count, sanctions_flags, ais_anomalies}"""
    drivers: list[RiskDriver] = []
    score = float(corridor["base_risk"])
    drivers.append(RiskDriver(label="Baseline geopolitical exposure",
                              contribution=corridor["base_risk"],
                              detail=corridor["description"]))

    price_vol = signals.get("price_vol_pct", 0.0)
    if price_vol:
        c = round(W_PRICE_VOL * price_vol, 1)
        score += c
        drivers.append(RiskDriver(label="Crude price volatility",
                                  contribution=c,
                                  detail=f"Brent 1-day move {price_vol:+.1f}%"))

    tone = signals.get("event_tone", 0.0)
    if tone:
        c = round(W_EVENT_TONE * abs(tone), 1)
        score += c
        drivers.append(RiskDriver(label="Geopolitical event tone (GDELT)",
                                  contribution=c,
                                  detail=f"Negative tone index {tone:.1f} near chokepoint"))

    count = signals.get("event_count", 0)
    if count:
        c = round(W_EVENT_COUNT * count, 1)
        score += c
        drivers.append(RiskDriver(label="Conflict/event density",
                                  contribution=c,
                                  detail=f"{count} relevant events (24h)"))

    sanctions = signals.get("sanctions_flags", 0)
    if sanctions:
        c = round(W_SANCTIONS * sanctions, 1)
        score += c
        drivers.append(RiskDriver(label="Sanctions exposure (OFAC)",
                                  contribution=c,
                                  detail=f"{sanctions} flagged entity/vessel(s)"))

    anomalies = signals.get("ais_anomalies", 0)
    if anomalies:
        c = round(W_AIS_ANOMALY * anomalies, 1)
        score += c
        drivers.append(RiskDriver(label="Tanker routing anomalies (AIS)",
                                  contribution=c,
                                  detail=f"{anomalies} rerouting/loitering pattern(s)"))

    score = max(0.0, min(100.0, score))
    confidence = 0.6 + 0.1 * min(4, sum(1 for k in
                 ("price_vol_pct", "event_tone", "event_count", "sanctions_flags", "ais_anomalies")
                 if signals.get(k)))

    return CorridorRisk(
        id=corridor["id"], name=corridor["name"], score=round(score, 1),
        level=_level(score), drivers=drivers, confidence=round(min(confidence, 0.95), 2),
        india_import_share=corridor["india_import_share"],
    )


def score_all(signals_by_corridor: dict[str, dict]) -> list[CorridorRisk]:
    return [score_corridor(c, signals_by_corridor.get(c["id"], {})) for c in corridors()]
