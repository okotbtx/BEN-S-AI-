"""Conservative BEN-S-AI Poisson and +EV engine.

Inputs must be verified by the caller. This module deliberately refuses to issue
a bet when xG samples, decimal odds, confirmed lineups or team-news checks are
missing. It does not fetch or fabricate live data.
"""
from __future__ import annotations
from math import exp
from typing import Any

MIN_EDGE = 0.04
FRACTIONAL_KELLY = 0.25
MAX_STAKE_FRACTION = 0.025

def _number(data: dict, key: str):
    try:
        value = float(data[key])
        return value if value == value and value > 0 else None
    except (KeyError, TypeError, ValueError):
        return None

def _truth(data: dict, key: str) -> bool:
    return str(data.get(key, "")).strip().lower() in {"true", "1", "yes"}

def _poisson_pmf(lam: float, goals: int) -> float:
    p = exp(-lam)
    for n in range(1, goals + 1):
        p *= lam / n
    return p

def probabilities(home_xg: float, away_xg: float, max_goals: int = 15) -> dict[str, float]:
    if home_xg <= 0 or away_xg <= 0 or max_goals < 8:
        raise ValueError("Expected goals must be positive and max_goals at least 8.")
    values = {"home_win": 0.0, "draw": 0.0, "away_win": 0.0,
              "over_2_5": 0.0, "under_2_5": 0.0, "btts_yes": 0.0}
    total = 0.0
    for h in range(max_goals + 1):
        for a in range(max_goals + 1):
            p = _poisson_pmf(home_xg, h) * _poisson_pmf(away_xg, a)
            total += p
            if h > a: values["home_win"] += p
            elif h == a: values["draw"] += p
            else: values["away_win"] += p
            if h + a > 2.5: values["over_2_5"] += p
            else: values["under_2_5"] += p
            if h > 0 and a > 0: values["btts_yes"] += p
    if total <= 0:
        raise ArithmeticError("Poisson score grid has zero probability mass.")
    return {key: value / total for key, value in values.items()} | {
        "btts_no": 1.0 - values["btts_yes"] / total
    }

def _devig(odds: list[float]) -> list[float]:
    if any(o <= 1 for o in odds):
        raise ValueError("Decimal odds must all be greater than 1.0.")
    inverse = [1.0 / o for o in odds]
    total = sum(inverse)
    return [x / total for x in inverse]

def _market(name: str, model_p: float, odds: float, fair_p: float) -> dict[str, Any]:
    edge = model_p - fair_p
    b = odds - 1.0
    kelly = max(0.0, ((b * model_p - (1.0 - model_p)) / b) * FRACTIONAL_KELLY)
    stake = min(MAX_STAKE_FRACTION, kelly)
    return {"market": name, "model_pct": round(model_p * 100, 2),
            "implied_pct": round(fair_p * 100, 2), "edge_pct": round(edge * 100, 2),
            "odds": odds, "ev_percentage": round((model_p * odds - 1.0) * 100, 2),
            "kelly_stake_pct": round(stake * 100, 2)}

def analyze_match(data: dict[str, Any], bankroll: float | None = None) -> dict[str, Any]:
    match = f"{data.get('home_team', 'Home')} vs {data.get('away_team', 'Away')}"
    required = ["home_xg_for", "home_xg_against", "away_xg_for", "away_xg_against",
                "odds_home", "odds_draw", "odds_away", "odds_over25", "odds_under25"]
    missing = [key for key in required if _number(data, key) is None]
    for key in ("odds_home", "odds_draw", "odds_away", "odds_over25", "odds_under25"):
        value = _number(data, key)
        if value is not None and value <= 1.0: missing.append(f"{key} must be decimal odds greater than 1.0")
    for key, label in (("odds_verified", "verified bookmaker odds"),
                       ("lineups_verified", "confirmed starting lineups"),
                       ("team_news_verified", "verified injury/suspension report")):
        if not _truth(data, key): missing.append(label)
    for key in ("home_sample", "away_sample"):
        sample = _number(data, key)
        if sample is None or sample < 5 or sample > 10: missing.append(f"{key} between 5 and 10")
    if missing:
        return {"match": match, "status": "insufficient_data", "projected_xg": {"home": 0.0, "away": 0.0},
                "probabilities": {k: {"model_pct": 0.0, "implied_pct": 0.0, "edge_pct": 0.0} for k in ("home_win", "draw", "away_win", "over_2_5")},
                "decision": {"action": "SKIP", "recommended_market": "None", "bookmaker_odds": 0.0, "ev_percentage": 0.0, "kelly_stake_pct": 0.0, "confidence_tier": "Low"},
                "risk_flags": missing, "rationale": "Critical verified inputs are missing; no probability edge or bet is issued."}
    hxg = (float(data["home_xg_for"]) + float(data["away_xg_against"])) / 2
    axg = (float(data["away_xg_for"]) + float(data["home_xg_against"])) / 2
    if hxg <= 0 or axg <= 0:
        return {"match": match, "status": "insufficient_data", "projected_xg": {"home": 0.0, "away": 0.0},
                "probabilities": {k: {"model_pct": 0.0, "implied_pct": 0.0, "edge_pct": 0.0} for k in ("home_win", "draw", "away_win", "over_2_5")},
                "decision": {"action": "SKIP", "recommended_market": "None", "bookmaker_odds": 0.0, "ev_percentage": 0.0, "kelly_stake_pct": 0.0, "confidence_tier": "Low"},
                "risk_flags": ["non-positive projected xG"], "rationale": "Projected xG is invalid; no bet is issued."}
    p = probabilities(hxg, axg)
    fair_1x2 = _devig([float(data[k]) for k in ("odds_home", "odds_draw", "odds_away")])
    fair_totals = _devig([float(data["odds_over25"]), float(data["odds_under25"])])
    markets = [
        _market("Home win", p["home_win"], float(data["odds_home"]), fair_1x2[0]),
        _market("Draw", p["draw"], float(data["odds_draw"]), fair_1x2[1]),
        _market("Away win", p["away_win"], float(data["odds_away"]), fair_1x2[2]),
        _market("Over 2.5", p["over_2_5"], float(data["odds_over25"]), fair_totals[0]),
        _market("Under 2.5", p["under_2_5"], float(data["odds_under25"]), fair_totals[1]),
    ]
    candidates = [m for m in markets if m["edge_pct"] >= MIN_EDGE * 100
                  and m["ev_percentage"] > 0 and m["kelly_stake_pct"] > 0]
    best = max(candidates, key=lambda m: m["edge_pct"]) if candidates else None
    flags = []
    if data.get("injury_status"): flags.append(str(data["injury_status"]))
    if data.get("fixture_congestion"): flags.append(str(data["fixture_congestion"]))
    if data.get("weather"): flags.append(str(data["weather"]))
    if not flags: flags.append("No additional variance flags supplied; verify team news before kickoff.")
    by_key = {"home_win": markets[0], "draw": markets[1], "away_win": markets[2], "over_2_5": markets[3]}
    output_probs = {key: {"model_pct": round(p[key] * 100, 2),
                          "implied_pct": by_key[key]["implied_pct"],
                          "edge_pct": by_key[key]["edge_pct"]} for key in by_key}
    tier = ("High" if best and best["edge_pct"] >= 8 else
            "Medium" if best and best["edge_pct"] >= 6 else "Low")
    return {
        "match": match, "status": "ready",
        "projected_xg": {"home": round(hxg, 2), "away": round(axg, 2)},
        "probabilities": output_probs,
        "decision": {"action": "BET" if best else "SKIP",
                     "recommended_market": best["market"] if best else "None",
                     "bookmaker_odds": best["odds"] if best else 0.0,
                     "ev_percentage": best["ev_percentage"] if best else 0.0,
                     "kelly_stake_pct": best["kelly_stake_pct"] if best else 0.0,
                     "confidence_tier": tier},
        "risk_flags": flags,
        "rationale": ("Model probability exceeds the no-vig market estimate by at least 4 percentage points and has positive expected value."
                      if best else "No market clears both the 4 percentage-point edge threshold and positive expected value."),
        "market_details": markets,
        "stake_amount": round(bankroll * best["kelly_stake_pct"] / 100, 2)
            if bankroll and bankroll > 0 and best else 0.0,
    }
