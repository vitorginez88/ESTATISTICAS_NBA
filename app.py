import streamlit as st
import pandas as pd
import plotly.express as px
from nba_api.stats.endpoints import leaguegamefinder

# 1. Configuração da página no Streamlit
st.set_page_config(page_title="NBA Analytics", page_icon="🏀", layout="wide")

st.title("🏀 Painel de Estatísticas Avançadas da NBA")
st.markdown("Analise o desempenho e as métricas de arremesso dos times em tempo real.")

# 2. Funções para cálculo de métricas avançadas
def calcular_efg(fgm, fga, fg3m):
    """Calcula o eFG% (Effective Field Goal Percentage)."""
    if fga == 0 or pd.isna(fga):
        return 0.0
    return round(((fgm + 0.5 * fg3m) / fga) * 100, 2)

def calcular_ts(pts, fga, fta):
    """Calcula o TS% (True Shooting Percentage)."""
    posse_estimada = fga + (0.44 * fta)
    if posse_estimada == 0 or pd.isna(posse_estimada):
        return 0.0
    return round((pts / (2 * posse_estimada)) * 100, 2)

# 3. Barra lateral para selecionar o time
st.sidebar.header("Filtros")
times_nba = {
    "Boston Celtics": 1610612738,
    "Los Angeles Lakers": 1610612747,
    "Golden State Warriors": 1610612744,
    "Miami Heat": 1610612748,
    "Chicago Bulls": 1610612741
}

time_selecionado = st.sidebar.selectbox("Escolha um time:", list(times_nba.keys()))
team_id = times_nba[time_selecionado]

# 4. Ingestão e Processamento dos dados
@st.cache_data(ttl=3600)  # Guarda os dados em cache por 1 hora para carregar rápido
def carregar_dados(team_id):
    # Busca jogos da liga
    game_finder = leaguegamefinder.LeagueGameFinder(team_id_nullable=team_id)
    df = game_finder.get_data_frames()[0]
    
    # Filtra apenas a temporada regular recente e ordena por data
    df['GAME_DATE'] = pd.to_datetime(df['GAME_DATE'])
    df = df.sort_values(by='GAME_DATE', ascending=True)
    
    # Aplica os cálculos de estatísticas avançadas
    df['eFG%'] = df.apply(lambda r: calcular_efg(r['FGM'], r['FGA'], r['FG3M']), axis=1)
    df['TS%'] = df.apply(lambda r: calcular_ts(r['PTS'], r['FGA'], r['FTA']), axis=1)
    
    return df

with st.spinner("Buscando dados na API da NBA..."):
    df_jogos = carregar_dados(team_id)

# 5. Exibição de Indicadores (KPIs)
ultimos_jogos = df_jogos.tail(10)
col1, col2, col3, col4 = st.columns(4)

col1.metric("Partidas Analisadas", len(df_jogos))
col2.metric("Média de Pontos", round(df_jogos['PTS'].mean(), 1))
col3.metric("Média eFG%", f"{round(df_jogos['eFG%'].mean(), 1)}%")
col4.metric("Média TS%", f"{round(df_jogos['TS%'].mean(), 1)}%")

st.divider()

# 6. Gráficos Interativos
col_graf1, col_graf2 = st.columns(2)

with col_graf1:
    st.subheader("Evolução da Eficiência de Arremesso (eFG%)")
    fig_efg = px.line(
        ultimos_jogos, 
        x='GAME_DATE', 
        y='eFG%', 
        text='MATCHUP',
        markers=True,
        title="Últimos 10 Jogos"
    )
    st.plotly_chart(fig_efg, use_container_width=True)

with col_graf2:
    st.subheader("Pontos por Partida")
    fig_pts = px.bar(
        ultimos_jogos, 
        x='GAME_DATE', 
        y='PTS', 
        color='WL',
        color_discrete_map={'W': '#2ca02c', 'L': '#d62728'},
        title="Vitórias (Verde) vs Derrotas (Vermelho)"
    )
    st.plotly_chart(fig_pts, use_container_width=True)

# 7. Tabela com Dados Brutos
st.subheader("Histórico Detalhado")
st.dataframe(
    df_jogos[['GAME_DATE', 'MATCHUP', 'WL', 'PTS', 'FGM', 'FGA', 'FG3M', 'eFG%', 'TS%']].sort_values(by='GAME_DATE', ascending=False),
    use_container_width=True
)