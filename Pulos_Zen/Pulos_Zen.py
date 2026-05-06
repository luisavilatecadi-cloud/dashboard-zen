import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta
import requests
from io import BytesIO

# 1. Configuração da Página
st.set_page_config(page_title="TECADI - Análise de Pulos", page_icon="🦘", layout="wide")

# ---------------------------------------------------------
# 2. ESTILO E CORES PADRÃO TECADI (COMPLETO)
# ---------------------------------------------------------
AZUL_ESCURO = "#133A68"
AZUL_TECADI = "#1D569B"
AZUL_CLARO_TECADI = "#009FE3"
CINZA_FUNDO = "#F8FAFC"

def formatar_br(valor):
    return f"{valor:,.0f}".replace(",", ".")

st.markdown(f"""
    <style>
    .stApp {{ background-color: #FFFFFF; }}
    .dash-header {{ border-left: 10px solid {AZUL_TECADI}; padding-left: 20px; margin-bottom: 20px; }}
    .dash-title {{ color: {AZUL_ESCURO}; font-size: 38px !important; font-weight: 800 !important; }}
    
    /* Sidebar Gradiente */
    [data-testid="stSidebar"] {{ background: linear-gradient(180deg, {AZUL_ESCURO} 0%, {AZUL_TECADI} 100%); }}
    .sidebar-label {{ color: white !important; font-size: 0.8rem !important; font-weight: 700 !important; margin-top: 20px; margin-bottom: 10px; display: block; }}

    /* Cards Métricas */
    div[data-testid="stMetric"] {{
        background-color: {CINZA_FUNDO} !important;
        border: 1px solid #E2E8F0 !important;
        padding: 15px !important;
        border-radius: 12px !important;
        transition: all 0.3s ease !important;
        box-shadow: 0 2px 4px rgba(0,0,0,0.05) !important;
    }}
    div[data-testid="stMetric"]:hover {{
        transform: translateY(-5px) !important;
        border-color: {AZUL_CLARO_TECADI} !important;
    }}
    div[data-testid="stMetric"] label p {{ color: {AZUL_ESCURO} !important; font-size: 16px !important; font-weight: 600 !important; }}
    div[data-testid="stMetric"] div[data-testid="stMetricValue"] {{ color: {AZUL_TECADI} !important; font-size: 28px !important; font-weight: 800 !important; }}

    /* Estilização do Slider e Sidebar */
    div[data-baseweb="tooltip"] {{ display: none !important; visibility: hidden !important; }}
    div[data-baseweb="slider"] > div > div {{ background: rgba(255, 255, 255, 0.2) !important; }}
    div[data-baseweb="slider"] > div > div > div {{ background: #FFFFFF !important; }}
    div[role="slider"] {{ background-color: {AZUL_CLARO_TECADI} !important; border: 2px solid white !important; }}
    div[data-baseweb="slider"] div {{ color: white !important; font-weight: 600 !important; }}
    
    [data-testid="stSidebar"] * {{ outline: none !important; border: none !important; box-shadow: none !important; }}
    [data-testid="stSidebar"] label p {{ color: white !important; }}
    </style>
""", unsafe_allow_html=True)

# ---------------------------------------------------------
# 3. MOTOR DE DADOS E LÓGICA DE NEGÓCIO
# ---------------------------------------------------------
URL_DATA = "https://tecadi-my.sharepoint.com/:x:/g/personal/luis_avila_tecadi_com_br/IQBdA_Yt563JR4yERPu4o5NwAc0XmKnxbR6NrGQehUHQ35k?download=1"

@st.cache_data(ttl=60)
def load_and_process_data(url):
    try:
        response = requests.get(url)
        df = pd.read_excel(BytesIO(response.content))
        
        # Ajuste de Data e Hora
        df['Data'] = pd.to_datetime(df['Data'])
        df['Timestamp'] = pd.to_datetime(df['Data'].dt.strftime('%Y-%m-%d') + ' ' + df['Hora'].astype(str))
        df = df.sort_values(by=['Usuario', 'Endereco', 'Timestamp'])
        
        # Regra de Pulos Reais (Janela de 5 min)
        df['Diff_Minutos'] = df.groupby(['Usuario', 'Endereco'])['Timestamp'].diff().dt.total_seconds() / 60
        df['Novo_Pulo'] = (df['Diff_Minutos'].isna()) | (df['Diff_Minutos'] > 5)
        
        df_pulos = df[df['Novo_Pulo'] == True].copy()
        
        # --- NOVAS COLUNAS: RUA E ESTRUTURA ---
        def classificar_estrutura(end):
            end = str(end).strip()
            # Flowrack: 13 dígitos e termina com letra
            if len(end) == 13 and end[-1].isalpha():
                return "Flowrack"
            # Picking e Pulmão baseados no 7º dígito
            if len(end) >= 7:
                d7 = end[6]
                if d7 in ['1', '2']: return "Picking"
                if d7 in ['3', '4', '5', '6', '7', '8']: return "Pulmão"
            return "Outros"

        df_pulos['Rua'] = df_pulos['Endereco'].astype(str).str[:2]
        df_pulos['Estrutura'] = df_pulos['Endereco'].apply(classificar_estrutura)
        
        return df_pulos, None
    except Exception as e:
        return None, str(e)

df_f_base, erro = load_and_process_data(URL_DATA)

if df_f_base is not None:
    # --- SIDEBAR (FILTROS GLOBAIS) ---
    with st.sidebar:
        st.image("https://tecadi.com.br/wp-content/uploads/2024/01/LOGO-HORIZONTAL_BRANCA_p.png.webp", width=200)
        st.markdown("---")
        
        st.markdown('<span class="sidebar-label">📅 INTERVALO DE TEMPO</span>', unsafe_allow_html=True)
        min_d, max_d = df_f_base['Data'].min().date(), df_f_base['Data'].max().date()
        date_range = st.slider("Período", min_value=min_d, max_value=max_d, value=(min_d, max_d), format="DD/MM/YYYY", label_visibility="collapsed")
        
       
        # --- NOVOS FILTROS SOLICITADOS ---
        st.markdown('<span class="sidebar-label"> FILTRO: ESTRUTURA</span>', unsafe_allow_html=True)
        est_filt = st.multiselect("Filtrar Estrutura", options=sorted(df_f_base['Estrutura'].unique()), label_visibility="collapsed")

        st.markdown('<span class="sidebar-label"> FILTRO: RUA</span>', unsafe_allow_html=True)
        rua_filt = st.multiselect("Filtrar Rua", options=sorted(df_f_base['Rua'].unique()), label_visibility="collapsed")

        st.markdown('<span class="sidebar-label"> FILTRO: PRODUTO</span>', unsafe_allow_html=True)
        # Nota: Como a lista de produtos pode ser gigante, o multiselect pode ficar lento. 
        # Usei o sorted para organizar.
        prod_filt = st.multiselect("Filtrar Produto", options=sorted(df_f_base['Produto'].unique()), label_visibility="collapsed")
        st.markdown('<span class="sidebar-label"> FILTRO: OPERADOR</span>', unsafe_allow_html=True)
        user_filt = st.multiselect("Filtrar Usuário", options=sorted(df_f_base['Usuario'].unique()), label_visibility="collapsed")


    # --- APLICAÇÃO DOS FILTROS NO DATAFRAME ---
    # 1. Filtro de Data (sempre aplicado)
    df_f = df_f_base[(df_f_base['Data'].dt.date >= date_range[0]) & (df_f_base['Data'].dt.date <= date_range[1])]

    # 2. Filtros Adicionais (só filtram se houver algo selecionado)
    if user_filt:
        df_f = df_f[df_f['Usuario'].isin(user_filt)]

    if est_filt:
        df_f = df_f[df_f['Estrutura'].isin(est_filt)]

    if rua_filt:
        df_f = df_f[df_f['Rua'].isin(rua_filt)]

    if prod_filt:
        df_f = df_f[df_f['Produto'].isin(prod_filt)]

    # --- TÍTULO ---
    st.markdown('<div class="dash-header"><div class="dash-title">Análise de Produtividade ZEN (Pulos Reais)</div></div>', unsafe_allow_html=True)

    # --- ABAS ---
    tab1, tab2, tab3 = st.tabs(["📊 Volume de Pulos", "📦 Mix de SKUs", "🏗️ Ruas e Estruturas"])

    # ---------------------------------------------------------
    # ABA 1: VOLUME E PRODUTIVIDADE
    # ---------------------------------------------------------
    with tab1:
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("Total de Pulos Reais", formatar_br(len(df_f)))
        m2.metric("Operadores Ativos", formatar_br(df_f['Usuario'].nunique()))
        m3.metric("Endereços Visitados", formatar_br(df_f['Endereco'].nunique()))
        dias_ativos = max(1, df_f['Data'].nunique())
        m4.metric("Média Pulos / Dia", formatar_br(len(df_f) / dias_ativos))

        st.divider()
        
        c_dir, c_esq = st.columns([2, 1])
        with c_dir:
            st.subheader("📈 Evolução de Movimentações (Pulos)")
            df_evol = df_f.groupby(df_f['Data'].dt.date).size().reset_index(name='Pulos')
            fig_evol = px.line(df_evol, x='Data', y='Pulos', color_discrete_sequence=[AZUL_TECADI], text='Pulos')
            fig_evol.update_traces(textposition="top center", mode='lines+markers+text')
            fig_evol.update_layout(plot_bgcolor='rgba(0,0,0,0)', xaxis_title=None, yaxis_title="Qtd Pulos")
            st.plotly_chart(fig_evol, use_container_width=True)

        with c_esq:
            st.subheader("🏆 Ranking Operadores")
            top_u = df_f['Usuario'].value_counts().head(10).reset_index()
            top_u.columns = ['Usuario', 'Pulos']
            fig_u = px.bar(top_u, x='Pulos', y='Usuario', orientation='h', color_discrete_sequence=[AZUL_ESCURO], text='Pulos')
            fig_u.update_layout(yaxis={'categoryorder':'total ascending'}, plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_u, use_container_width=True)

    # ---------------------------------------------------------
    # ABA 2: ANÁLISE DE SKUS ÚNICOS
    # ---------------------------------------------------------
    with tab2:
        st.subheader("📦 Diversidade de Produtos por Operador")
        col_s1, col_s2 = st.columns(2)
        
        with col_s1:
            st.markdown("**Top 15 Operadores por Mix de SKUs**")
            # Conta quantos SKUs diferentes cada operador tocou
            df_sku_count = df_f.groupby('Usuario')['Produto'].nunique().reset_index(name='SKUs_Unicos')
            df_sku_count = df_sku_count.sort_values('SKUs_Unicos', ascending=False).head(15)
            fig_sku = px.bar(df_sku_count, x='SKUs_Unicos', y='Usuario', orientation='h', color_discrete_sequence=[AZUL_CLARO_TECADI], text='SKUs_Unicos')
            fig_sku.update_layout(yaxis={'categoryorder':'total ascending'}, plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_sku, use_container_width=True)
            
        with col_s2:
            st.markdown("**Top 15 Produtos Mais Movimentados**")
            df_rec_p = df_f['Produto'].value_counts().head(15).reset_index()
            df_rec_p.columns = ['Produto', 'Qtd']
            fig_p = px.bar(df_rec_p, x='Qtd', y='Produto', orientation='h', color_discrete_sequence=["#FF7F0E"], text='Qtd')
            fig_p.update_layout(yaxis={'categoryorder':'total ascending'}, plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_p, use_container_width=True)

    # ---------------------------------------------------------
    # ABA 3: RUAS E ESTRUTURAS FÍSICAS
    # ---------------------------------------------------------
    with tab3:
        col_r1, col_r2 = st.columns(2)
        
        with col_r1:
            st.subheader("🛣️ Pulos por Rua (2 primeiros dígitos)")
            df_ruas = df_f['Rua'].value_counts().reset_index()
            df_ruas.columns = ['Rua', 'Pulos']
            fig_rua = px.bar(df_ruas, x='Rua', y='Pulos', color='Pulos', color_continuous_scale='Blues', text='Pulos')
            fig_rua.update_layout(plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_rua, use_container_width=True)

        with col_r2:
            st.subheader("🏗️ Tipo de Estrutura de Armazenagem")
            df_est = df_f['Estrutura'].value_counts().reset_index()
            df_est.columns = ['Estrutura', 'Qtd']
            fig_est = px.bar(df_est, x='Estrutura', y='Qtd', color='Estrutura', 
                             color_discrete_map={"Pulmão": AZUL_ESCURO, "Picking": AZUL_CLARO_TECADI, "Flowrack": "#FF7F0E", "Outros": "#CBD5E0"},
                             text='Qtd')
            fig_est.update_layout(plot_bgcolor='rgba(0,0,0,0)')
            st.plotly_chart(fig_est, use_container_width=True)

        st.divider()
        st.subheader("📍 Detalhe por Endereço (Top 15)")
        df_rec_e = df_f['Endereco'].value_counts().head(15).reset_index()
        df_rec_e.columns = ['Endereco', 'Qtd']
        fig_e = px.bar(df_rec_e, x='Qtd', y='Endereco', orientation='h', color_discrete_sequence=[AZUL_TECADI], text='Qtd')
        fig_e.update_layout(yaxis={'categoryorder':'total ascending'}, plot_bgcolor='rgba(0,0,0,0)')
        st.plotly_chart(fig_e, use_container_width=True)

    # ---------------------------------------------------------
    # 4. TABELA COM FILTROS ESPECÍFICOS (FINAL DA PÁGINA)
    # ---------------------------------------------------------
    st.divider()
    st.subheader("🔍 Detalhamento e Filtros da Tabela")
    
    f1, f2, f3, f4 = st.columns(4)
    with f1:
        t_user = st.multiselect("Filtrar Usuário", options=sorted(df_f['Usuario'].unique()), key="filter_user")
    with f2:
        t_prod = st.text_input("Filtrar Produto (SKU)", key="filter_prod")
    with f3:
        t_end = st.text_input("Filtrar Endereço", key="filter_end")
    with f4:
        datas_disponiveis = sorted(df_f['Data'].dt.date.unique(), reverse=True)
        t_data = st.multiselect("Filtrar Data", options=datas_disponiveis, key="filter_date")

    # Lógica de filtragem da tabela
    df_tab = df_f.copy()
    if t_user:
        df_tab = df_tab[df_tab['Usuario'].isin(t_user)]
    if t_prod:
        df_tab = df_tab[df_tab['Produto'].astype(str).str.contains(t_prod, case=False)]
    if t_end:
        df_tab = df_tab[df_tab['Endereco'].astype(str).str.contains(t_end, case=False)]
    if t_data:
        df_tab = df_tab[df_tab['Data'].dt.date.isin(t_data)]

    st.dataframe(
        df_tab[['Data', 'Hora', 'Usuario', 'Endereco', 'Rua', 'Estrutura', 'Produto']],
        use_container_width=True, 
        hide_index=True,
        column_config={
            "Data": st.column_config.DateColumn("Data", format="DD/MM/YYYY")
        }
    )

else:
    st.error("❌ Não foi possível carregar os dados do OneDrive.")
    if erro: st.info(f"Erro técnico: {erro}")
