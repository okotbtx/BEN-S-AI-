import streamlit as st
import pandas as pd
from pathlib import Path
from prediction_engine import probabilities, team_rates

st.set_page_config(page_title='BEN-S-AI Football Dashboard', page_icon='⚽', layout='wide')
DATA = Path(__file__).parent / 'data'
st.title('⚽ BEN-S-AI Football Dashboard')
st.caption('Independent match estimates • Transparent Poisson model • No fabricated live data')

@st.cache_data
def load_csv(path):
    try:
        return pd.read_csv(path) if path.exists() else pd.DataFrame()
    except Exception:
        return pd.DataFrame()

fixtures = load_csv(DATA / 'fixtures.csv')
results = load_csv(DATA / 'results.csv')
def has_columns(df, cols):
    return not df.empty and set(cols).issubset(df.columns)

tabs = st.tabs(['Upcoming fixtures', 'Played matches', 'Popular matches', 'AI predictions', 'Data guide'])
with tabs[0]:
    st.subheader('Upcoming fixtures')
    if has_columns(fixtures, ['date','competition','home_team','away_team']):
        st.dataframe(fixtures, use_container_width=True, hide_index=True)
    else: st.info('No verified fixtures loaded. Add data/fixtures.csv using the Data guide.')
with tabs[1]:
    st.subheader('Played matches')
    if has_columns(results, ['date','competition','home_team','away_team','home_goals','away_goals']):
        st.dataframe(results.sort_values('date', ascending=False), use_container_width=True, hide_index=True)
    else: st.info('No completed match results loaded. Add data/results.csv using the Data guide.')
with tabs[2]:
    st.subheader('Popular matches')
    if has_columns(fixtures, ['home_team','away_team','popular_score']):
        ranked = fixtures.copy()
        ranked['popular_score'] = pd.to_numeric(ranked['popular_score'], errors='coerce')
        st.dataframe(ranked.sort_values('popular_score', ascending=False).head(20), use_container_width=True, hide_index=True)
        st.caption('Popularity uses only the supplied popular_score column.')
    else: st.info('Popularity data is unavailable. Add a verified popular_score; the dashboard will not guess.')
with tabs[3]:
    st.subheader('Independent AI predictions')
    if not has_columns(results, ['home_team','away_team','home_goals','away_goals']):
        st.warning('Predictions need verified completed match history in data/results.csv.')
    elif not has_columns(fixtures, ['home_team','away_team']): st.info('Add fixtures to data/fixtures.csv.')
    else:
        for _, match in fixtures.iterrows():
            home, away = str(match['home_team']), str(match['away_team'])
            with st.container(border=True):
                st.markdown(f'**{home} vs {away}**')
                rates = team_rates(results, home, away)
                if rates is None:
                    st.warning('Insufficient history: at least 3 completed matches per team are required.')
                    continue
                hxg, axg, hn, an = rates
                p = probabilities(hxg, axg)
                c = st.columns(3)
                c[0].metric('Home win', f"{p['home_win']:.1%}")
                c[1].metric('Draw', f"{p['draw']:.1%}")
                c[2].metric('Away win', f"{p['away_win']:.1%}")
                c = st.columns(3)
                c[0].metric('Over 2.5', f"{p['over_2_5']:.1%}")
                c[1].metric('Under 2.5', f"{p['under_2_5']:.1%}")
                c[2].metric('BTTS yes', f"{p['btts_yes']:.1%}")
                st.caption(f'Estimated goals: {home} {hxg:.2f} – {axg:.2f} {away}. Samples: {hn} and {an} matches.')
                st.caption('Estimates are not guarantees or betting recommendations.')
with tabs[4]:
    st.subheader('Data guide')
    st.write('Create a data folder. fixtures.csv needs date, competition, home_team, away_team. Optional popular_score must come from a real source. results.csv needs date, competition, home_team, away_team, home_goals, away_goals. The starter model uses goals for and against, not xG, odds, injuries, lineups, or live feeds. Missing inputs are shown rather than guessed.')
    st.code('python -m pip install -r requirements.txt\nstreamlit run app.py', language='bash')
st.divider()
st.caption('Football outcomes are uncertain. Only bet where legal and never stake money you cannot afford to lose.')
