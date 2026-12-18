# BEN-S-AI Football Betting Intelligence

A Netlify-compatible static dashboard plus a Python Poisson/+EV analysis module.

## Dashboard
The Netlify site reads optional `data/fixtures.csv` and `data/results.csv`. Use the **Import CSV** control to preview files in the current browser session. A browser upload is not a permanent deployment or data feed.

### fixtures.csv
Required columns:
`date,competition,home_team,away_team,home_xg_for,home_xg_against,away_xg_for,away_xg_against,home_sample,away_sample,odds_home,odds_draw,odds_away,odds_over25,odds_under25,odds_verified,lineups_verified,team_news_verified`

Optional:
`popular_score,injury_status,fixture_congestion,weather`

xG columns must be recent per-match averages based on 5–10 matches and documented home/away splits. Decimal odds must be greater than 1.0. Verification fields must only be true after checking the relevant source.

### results.csv
`date,competition,home_team,away_team,home_goals,away_goals,prediction_market,prediction_selection`

Include prediction_market and prediction_selection to settle BEN-S-AI's earlier selections as WIN or LOSS. Without those fields, results are shown as result-only, not falsely attributed to the model.

## Model rules
- Independent Poisson score grid, normalized over 0–15 goals.
- 1X2 and Over/Under 2.5 market probabilities.
- Bookmaker margin removed separately for each market using proportional normalization.
- A selection qualifies only when model probability is at least 4.0 percentage points above the no-vig market probability and expected value is positive.
- Stake uses 0.25 fractional Kelly, capped at 2.5% of bankroll.
- Missing xG sample, verified odds, confirmed lineups or verified team-news checks causes `insufficient_data` / SKIP.
- Popularity ranking is shown only when a real `popular_score` is supplied.

## Python
```bash
python -m pip install -r requirements.txt
python -c "from prediction_engine import analyze_match; print('BEN-S-AI engine ready')"
```
For Streamlit:
```bash
streamlit run app.py
```

## Limitations and responsible use
No live sports-data or bookmaker API is configured. The dashboard does not fetch or invent current odds, xG, lineups, injuries or popularity. Validate probability calibration and out-of-sample performance before any real-world use. Football betting involves risk; only bet where legal and never stake money you cannot afford to lose.
