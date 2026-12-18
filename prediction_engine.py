"""Transparent Poisson football predictions from user-supplied match history."""
from math import exp, factorial

def _pmf(lam, goals):
    if lam < 0:
        raise ValueError("Expected goals must be non-negative.")
    return exp(-lam) * (lam ** goals) / factorial(goals)

def probabilities(home_xg, away_xg, max_goals=10):
    matrix = [[_pmf(home_xg, h) * _pmf(away_xg, a)
               for a in range(max_goals + 1)] for h in range(max_goals + 1)]
    home = draw = away = over25 = btts = 0.0
    for h, row in enumerate(matrix):
        for a, p in enumerate(row):
            if h > a: home += p
            elif h == a: draw += p
            else: away += p
            if h + a >= 3: over25 += p
            if h > 0 and a > 0: btts += p
    return {"home_win": home, "draw": draw, "away_win": away,
            "over_2_5": over25, "under_2_5": 1-over25,
            "btts_yes": btts, "btts_no": 1-btts}

def team_rates(matches, home_team, away_team, min_matches=3):
    def rates(team):
        scored, conceded = [], []
        for _, row in matches.iterrows():
            h, a = str(row["home_team"]), str(row["away_team"])
            hg, ag = float(row["home_goals"]), float(row["away_goals"])
            if h == team: scored.append(hg); conceded.append(ag)
            elif a == team: scored.append(ag); conceded.append(hg)
        if len(scored) < min_matches: return None
        return sum(scored)/len(scored), sum(conceded)/len(conceded), len(scored)
    hr, ar = rates(home_team), rates(away_team)
    if hr is None or ar is None: return None
    return max(.05, (hr[0]+ar[1])/2), max(.05, (ar[0]+hr[1])/2), hr[2], ar[2]
