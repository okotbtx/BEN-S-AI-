# BEN-S-AI- Football Dashboard

A Streamlit dashboard for upcoming fixtures, played matches, popularity-ranked fixtures when a real popularity score is supplied, and independent Poisson-based estimates.

## Run locally

```bash
python -m pip install -r requirements.txt
streamlit run app.py
```

## Data files

Create a data/ directory.

fixtures.csv required columns: date, competition, home_team, away_team. Optional popular_score must come from a real documented source.

results.csv required columns: date, competition, home_team, away_team, home_goals, away_goals.

The dashboard does not invent live fixtures or popularity rankings. Predictions require at least three completed matches involving each team. The starter model uses observed goals for and against; it does not yet use xG, bookmaker odds, injuries, confirmed lineups, or live feeds.

## Model limitations

This Poisson model is a transparent baseline, not a guarantee of accuracy. Validate it on out-of-sample historical matches and assess calibration before relying on it. Do not treat a model probability as a betting edge without calibrated probabilities and verified current odds.

Responsible use: football outcomes are uncertain. Only bet where legal and never stake money you cannot afford to lose.
