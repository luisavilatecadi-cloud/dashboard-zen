import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import requests
from io import BytesIO

# ─────────────────────────────────────────────────────────────
# CONFIGURAÇÃO E IDENTIDADE VISUAL TECADI
# ─────────────────────────────────────────────────────────────
st.set_page_config(page_title="TECADI - Gestão de Inventários", page_icon="📦", layout="wide")

AZUL_ESCURO  = "#133A68"
AZUL_TECADI  = "#1D569B"
AZUL_CLARO   = "#009FE3"
CINZA_FUNDO  = "#F8FAFC"

# Paleta customizada estrita entre tons de azul Tecadi e variações de cinza operacional
PALETA_TECADI_CINZA = [AZUL_ESCURO, AZUL_TECADI, AZUL_CLARO, "#64748B", "#94A3B8", "#CBD5E1", "#E2E8F0"]

st.markdown(f"""
<style>
.stApp {{ background-color: #FFFFFF; }}
.dash-header {{ border-left: 10px solid {AZUL_TECADI}; padding-left: 20px; margin-bottom: 20px; }}
.dash-title  {{ color: {AZUL_ESCURO}; font-size: 36px !important; font-weight: 800 !important; }}
.dash-sub    {{ color: #64748B; font-size: 15px; margin-top: -10px; }}
.sidebar-label {{ color: white !important; font-size: 0.78rem !important; font-weight: 700 !important;
                  margin-top: 18px; margin-bottom: 6px; display: block; text-transform: uppercase; }}
[data-testid="stSidebar"] {{ background: linear-gradient(180deg, {AZUL_ESCURO} 0%, {AZUL_TECADI} 100%); }}
[data-testid="stSidebar"] label p {{ color: white !important; }}
[data-testid="stSidebar"] * {{ outline: none !important; box-shadow: none !important; }}

div[data-testid="stMetric"] {{
    background-color: {CINZA_FUNDO} !important; border: 1px solid #E2E8F0 !important;
    padding: 15px !important; border-radius: 12px !important;
    box-shadow: 0 2px 4px rgba(0,0,0,0.05) !important; transition: all 0.3s ease !important;
}}
div[data-testid="stMetric"]:hover {{ transform: translateY(-4px) !important; border-color: {AZUL_CLARO} !important; }}
div[data-testid="stMetric"] label p {{ color: {AZUL_ESCURO} !important; font-size: 14px !important; font-weight: 600 !important; }}
div[data-testid="stMetric"] div[data-testid="stMetricValue"] {{ color: {AZUL_TECADI} !important; font-size: 24px !important; font-weight: 800 !important; }}

/* ─── ENGENHARIA DO SLIDER DO PROJETO DE PULOS (CORREÇÃO DEFINITIVA) ─── */
div[data-baseweb="tooltip"] {{ display: none !important; visibility: hidden !important; }}
div[data-baseweb="slider"] > div > div {{ background: rgba(255, 255, 255, 0.2) !important; }}
div[data-baseweb="slider"] > div > div > div {{ background: #FFFFFF !important; }}
div[role="slider"] {{ background-color: {AZUL_CLARO} !important; border: 2px solid white !important; }}
div[data-baseweb="slider"] div {{ color: white !important; font-weight: 600 !important; }}
</style>
""", unsafe_allow_html=True)

# ─────────────────────────────────────────────────────────────
# CARGA DE DADOS
# ─────────────────────────────────────────────────────────────
URL_DATA = "https://tecadi-my.sharepoint.com/:x:/g/personal/luis_avila_tecadi_com_br/IQDBBuRxJ89NQbfrYBswn3kCAewzJtzdRKk0b1ezzUcCaHg?download=1"

def parse_tempo(col):
    """Converte string HH:MM:SS em total de minutos."""
    def _conv(v):
        try:
            h, m, s = str(v).strip().split(":")
            return int(h) * 60 + int(m) + int(s) / 60
        except Exception:
            return None
    return col.apply(_conv)

def parse_dt(col):
    return pd.to_datetime(col, format="%d/%m/%Y-%H:%M:%S", errors="coerce")

def formatar_horas_min(minutos):
    """Converte minutos decimais para string no formato XhYm."""
    if pd.isna(minutos) or minutos < 0:
        return "—"
    tot_min = int(round(minutos))
    hrs = tot_min // 60
    mns = tot_min % 60
    return f"{hrs}h{mns:02d}m"

@st.cache_data(ttl=120)
def load_data(url):
    try:
        r = requests.get(url, timeout=30)
        r.raise_for_status()
        df = pd.read_excel(BytesIO(r.content))

        df["Criado em"]        = parse_dt(df["Criado em"])
        df["Inicializada em"]  = parse_dt(df["Inicializada em"])
        df["Finalizada em"]    = parse_dt(df["Finalizada em"])

        df["min_execucao"] = parse_tempo(df["Tempo em execução"])
        df["min_aberto"]   = parse_tempo(df["Tempo em aberto"])

        df["Eficiência (%)"] = (df["End. realizados"] / df["End. previstos"].replace(0, pd.NA) * 100).round(1)
        df["Data"]           = df["Criado em"].dt.date

        return df, None
    except Exception as e:
        return None, str(e)

df_base, erro = load_data(URL_DATA)

# ─────────────────────────────────────────────────────────────
# SIDEBAR — FILTROS GERAIS
# ─────────────────────────────────────────────────────────────
if df_base is not None:
    with st.sidebar:
        st.image("https://tecadi.com.br/wp-content/uploads/2024/01/LOGO-HORIZONTAL_BRANCA_p.png.webp", width=190)
        st.markdown("---")

        st.markdown('<span class="sidebar-label">📅 Período</span>', unsafe_allow_html=True)
        datas = sorted(df_base["Data"].dropna().unique())
        d_min, d_max = datas[0], datas[-1]
        date_range = st.slider("Período", min_value=d_min, max_value=d_max,
                               value=(d_min, d_max), format="DD/MM/YY", label_visibility="collapsed")

        st.markdown('<span class="sidebar-label">📌 Status</span>', unsafe_allow_html=True)
        f_status = st.multiselect("Status", options=sorted(df_base["Status"].unique()), label_visibility="collapsed")

        st.markdown('<span class="sidebar-label">🏭 Cliente</span>', unsafe_allow_html=True)
        f_cliente = st.multiselect("Cliente", options=sorted(df_base["Cliente"].unique()), label_visibility="collapsed")

    # ─── FILTRAGEM BASE ───────────────────────────────────────
    df = df_base[(df_base["Data"] >= date_range[0]) & (df_base["Data"] <= date_range[1])].copy()
    if f_status:   df = df[df["Status"].isin(f_status)]
    if f_cliente:  df = df[df["Cliente"].isin(f_cliente)]

    # ─────────────────────────────────────────────────────────────
    # HEADER
    # ─────────────────────────────────────────────────────────────
    st.markdown("""
    <div class="dash-header">
        <div class="dash-title">📦 Gestão de Inventários</div>
        <div class="dash-sub">Acompanhamento operacional · Produtividade · SLA · Eficiência</div>
    </div>
    """, unsafe_allow_html=True)

    tab1, tab2, tab3 = st.tabs(["📊 Visão Geral", "📋 Análise por Tarefa", "🔍 Detalhes"])

    # ═════════════════════════════════════════════════════════════
    # ABA 1 — VISÃO GERAL
    # ═════════════════════════════════════════════════════════════
    with tab1:
        total        = len(df)
        finalizadas  = (df["Status"] == "Finalizado").sum()
        perc_conc    = round(finalizadas / total * 100, 1) if total else 0
        media_exec   = df["min_execucao"].mean()
        
        total_exec_tempo   = df["min_execucao"].sum()
        media_aberto_tempo = df["min_aberto"].mean()
        total_aberto_tempo = df["min_aberto"].sum()
        
        total_enderecos = df["End. realizados"].sum()
        df_end_dia = df.groupby("Data")["End. realizados"].sum()
        media_enderecos_dia = df_end_dia.mean() if not df_end_dia.empty else 0

        linha1_c1, table1_c2, linha1_c3, linha1_c4 = st.columns(4)
        linha1_c1.metric("Total de Tarefas",         total)
        table1_c2.metric("% Conclusão",              f"{perc_conc}%")
        linha1_c3.metric("Média de Endereços Dia",   f"{media_enderecos_dia:.0f}")
        linha1_c4.metric("Total de Endereços",       f"{total_enderecos:.0f}")

        linha2_c1, linha2_c2, linha2_c3, linha2_c4 = st.columns(4)
        linha2_c1.metric("Tempo Médio Exec.",        formatar_horas_min(media_exec))
        linha2_c2.metric("Tempo Total Exec.",        formatar_horas_min(total_exec_tempo))
        linha2_c3.metric("Tempo Médio Aberto",       formatar_horas_min(media_aberto_tempo))
        linha2_c4.metric("Tempo Total Aberto",       formatar_horas_min(total_aberto_tempo))

        st.divider()
        
        st.subheader("📈 Tarefas por Dia por Cliente")
        df_dia_cli = df.groupby(["Data", "Cliente"]).size().reset_index(name="Tarefas")
        fig_dia_cli = px.bar(df_dia_cli, x="Data", y="Tarefas", color="Cliente", 
                             barmode="stack", color_discrete_sequence=PALETA_TECADI_CINZA, text="Tarefas")
        fig_dia_cli.update_traces(textposition="inside")
        fig_dia_cli.update_layout(plot_bgcolor="white", paper_bgcolor="white",
                                  height=240, margin=dict(t=10, b=15, l=0, r=0),
                                  xaxis=dict(showgrid=False, tickformat="%d/%m"),
                                  yaxis=dict(showgrid=True, gridcolor="#F1F5F9"))
        st.plotly_chart(fig_dia_cli, use_container_width=True)

        st.divider()
        col_c, col_d = st.columns(2)

        with col_c:
            st.subheader("⏱️ Tempo Médio Aberto por Cliente")
            df_tempo_cli = df.groupby("Cliente")["min_aberto"].mean().reset_index()
            df_tempo_cli["Texto_Tempo"] = df_tempo_cli["min_aberto"].apply(formatar_horas_min)
            df_tempo_cli = df_tempo_cli.sort_values("min_aberto", ascending=True)
            
            fig_t_cli = px.bar(df_tempo_cli, x="min_aberto", y="Cliente", orientation="h", text="Texto_Tempo",
                               color_discrete_sequence=[AZUL_ESCURO], labels={"min_aberto": "Tempo médio aberto"})
            fig_t_cli.update_layout(plot_bgcolor="rgba(0,0,0,0)", height=220, margin=dict(t=10, b=10, l=0, r=0),
                                     xaxis=dict(showticklabels=False, showgrid=False))
            st.plotly_chart(fig_t_cli, use_container_width=True)

        with col_d:
            st.subheader("⏱️ Tempo Médio Aberto por Data")
            df_tempo_data = df.groupby("Data")["min_aberto"].mean().reset_index()
            df_tempo_data["Texto_Tempo"] = df_tempo_data["min_aberto"].apply(formatar_horas_min)
            
            fig_t_data = px.bar(df_tempo_data, x="Data", y="min_aberto", text="Texto_Tempo",
                               color_discrete_sequence=[AZUL_CLARO], labels={"min_aberto": "Tempo médio aberto"})
            fig_t_data.update_layout(plot_bgcolor="rgba(0,0,0,0)", height=220, margin=dict(t=10, b=10, l=0, r=0),
                                     xaxis=dict(tickformat="%d/%m"), yaxis=dict(showticklabels=False, showgrid=False))
            st.plotly_chart(fig_t_data, use_container_width=True)

        st.divider()
        
        st.subheader("📊 Média de Endereços Executados por Tarefa")
        df_med_dia = df.groupby("Data")["End. realizados"].mean().reset_index(name="Media_End")
        fig_med_dia = px.bar(df_med_dia, x="Data", y="Media_End", text=df_med_dia["Media_End"].round(1),
                             color_discrete_sequence=[AZUL_TECADI])
        fig_med_dia.update_layout(plot_bgcolor="rgba(0,0,0,0)", height=220, margin=dict(t=10, b=10, l=0, r=0),
                                  xaxis=dict(tickformat="%d/%m"))
        st.plotly_chart(fig_med_dia, use_container_width=True)

    # ═════════════════════════════════════════════════════════════
    # ABA 2 — ANÁLISE POR TAREFA (EIXO MULTINÍVEL CORRIGIDO)
    # ═════════════════════════════════════════════════════════════
    with tab2:
        st.subheader("📋 Performance Operacional Estruturada por Tarefa")

        df_task = df.groupby(["Data", "Código"]).agg(
            Tempo_Aberto_Min=("min_aberto", "sum"),
            End_Realizados=("End. realizados", "sum")
        ).reset_index()
        
        df_task = df_task.sort_values(by=["Data", "Código"], ascending=[True, True])
        
        df_task["Data_Formatada"] = pd.to_datetime(df_task["Data"]).dt.strftime('%d/%m/%Y')
        df_task["Código"] = df_task["Código"].astype(str)
        df_task["Texto_Tempo_Aberto"] = df_task["Tempo_Aberto_Min"].apply(formatar_horas_min)
        
        # Estrutura multidimensional nativa para o eixo X do Plotly multinível
        eixo_x_multinivel = [df_task["Data_Formatada"].tolist(), df_task["Código"].tolist()]
        
        col_t1, col_t2 = st.columns(2)
        
        with col_t1:
            st.markdown("**Tempo em Aberto por Tarefa**")
            
            fig_t_task = go.Figure()
            fig_t_task.add_trace(go.Bar(
                x=eixo_x_multinivel,
                y=df_task["Tempo_Aberto_Min"],
                text=df_task["Texto_Tempo_Aberto"],
                textposition="outside",
                marker_color=AZUL_ESCURO
            ))
            
            fig_t_task.update_layout(
                plot_bgcolor="white", 
                height=420, 
                margin=dict(t=30, b=40, l=10, r=10),
                xaxis=dict(
                    type="multicategory",      # Define explicitamente o tipo do eixo para categorias agrupadas
                    categoryorder="trace",     # Mantém a ordem sequencial cronológica natural dos dados
                    showdividers=True,         # Ativa as linhas divisórias verticais entre os blocos (Conceito do Excel)
                    dividercolor="#CBD5E1",    # Cor discreta para a linha separadora
                    title=None
                ),
                yaxis=dict(
                    showticklabels=False, 
                    showgrid=True,
                    gridcolor="#F1F5F9",
                    range=[0, df_task["Tempo_Aberto_Min"].max() * 1.15]
                )
            )
            st.plotly_chart(fig_t_task, use_container_width=True)
            
        with col_t2:
            st.markdown("**Quantidade de Endereços Executados por Tarefa**")
            
            fig_end_task = go.Figure()
            fig_end_task.add_trace(go.Bar(
                x=eixo_x_multinivel,
                y=df_task["End_Realizados"],
                text=df_task["End_Realizados"],
                textposition="outside",
                marker_color=AZUL_CLARO
            ))
            
            fig_end_task.update_layout(
                plot_bgcolor="white", 
                height=420, 
                margin=dict(t=30, b=40, l=10, r=10),
                xaxis=dict(
                    type="multicategory",
                    categoryorder="trace",
                    showdividers=True,
                    dividercolor="#CBD5E1",
                    title=None
                ),
                yaxis=dict(
                    showgrid=True,
                    gridcolor="#F1F5F9",
                    range=[0, df_task["End_Realizados"].max() * 1.15]
                )
            )
            st.plotly_chart(fig_end_task, use_container_width=True)

    # ═════════════════════════════════════════════════════════════
    # ABA 3 — DETALHES
    # ═════════════════════════════════════════════════════════════
    with tab3:
        st.subheader("📊 Resumo Analítico (Fixado em Eixos: DATA > Tarefa)")
        
        df_analitico_base = df.groupby(["Data", "Código"]).agg(
            Status_Atual=("Status", "first"),
            Tempo_Medio_Aberto_Min=("min_aberto", "mean"),
            Qtd_Enderecos_Realizados=("End. realizados", "sum")
        ).reset_index()
        
        df_analitico_base["Tempo Médio Aberto"] = df_analitico_base["Tempo_Medio_Aberto_Min"].apply(formatar_horas_min)
        df_analitico_final = df_analitico_base[["Data", "Código", "Status_Atual", "Tempo Médio Aberto", "Qtd_Enderecos_Realizados"]].copy()
        df_analitico_final.columns = ["Data", "Código da Tarefa", "Status", "Tempo Médio Aberto", "Qtd Endereços Realizados"]
        df_analitico_final["Código da Tarefa"] = df_analitico_final["Código da Tarefa"].astype(str)
        
        f_an_col1, f_an_col2, f_an_col3 = st.columns(3)
        with f_an_col1:
            filtro_an_data = st.multiselect("Filtrar Data (Resumo)", options=sorted(df_analitico_final["Data"].unique()))
        with f_an_col2:
            filtro_an_cod  = st.multiselect("Filtrar Código (Resumo)", options=sorted(df_analitico_final["Código da Tarefa"].unique()))
        with f_an_col3:
            filtro_an_stat = st.multiselect("Filtrar Status (Resumo)", options=sorted(df_analitico_final["Status"].unique()))
            
        df_an_filtrado = df_analitico_final.copy()
        if filtro_an_data: df_an_filtrado = df_an_filtrado[df_an_filtrado["Data"].isin(filtro_an_data)]
        if filtro_an_cod:  df_an_filtrado = df_an_filtrado[df_an_filtrado["Código da Tarefa"].isin(filtro_an_cod)]
        if filtro_an_stat: df_an_filtrado = df_an_filtrado[df_an_filtrado["Status"].isin(filtro_an_stat)]

        st.dataframe(df_an_filtrado.sort_values(by=["Data", "Código da Tarefa"]), 
                     use_container_width=True, hide_index=True, column_config={})
        
        st.divider()

        st.subheader("🔍 Tabela de Tarefas Completa")

        df_tab = df.copy()
        df_tab["Código"] = df_tab["Código"].astype(str)
        
        f_tb_col1, f_tb_col2, f_tb_col3, f_tb_col4 = st.columns(4)
        with f_tb_col1:
            filtro_tb_filial = st.multiselect("Filtrar Filial", options=sorted(df_tab["Filial"].dropna().unique()))
        with f_tb_col2:
            filtro_tb_cod    = st.multiselect("Filtrar Código", options=sorted(df_tab["Código"].unique()))
        with f_tb_col3:
            filtro_tb_client = st.multiselect("Filtrar Cliente", options=sorted(df_tab["Cliente"].dropna().unique()))
        with f_tb_col4:
            filtro_tb_origem = st.multiselect("Filtrar Origem", options=sorted(df_tab["Origem"].dropna().unique()))

        if filtro_tb_filial: df_tab = df_tab[df_tab["Filial"].isin(filtro_tb_filial)]
        if filtro_tb_cod:    df_tab = df_tab[df_tab["Código"].isin(filtro_tb_cod)]
        if filtro_tb_client: df_tab = df_tab[df_tab["Cliente"].isin(filtro_tb_client)]
        if filtro_tb_origem: df_tab = df_tab[df_tab["Origem"].isin(filtro_tb_origem)]

        colunas = ["Filial", "Código", "Status", "Cliente", "Origem",
                   "End. previstos", "End. realizados", "Eficiência (%)",
                   "Tempo em execução", "Tempo em aberto",
                   "Iniciada por", "Finalizada por", "Observação"]
        
        st.dataframe(df_tab[colunas], use_container_width=True, hide_index=True, column_config={})

        # ─── Exportar Excel ───────────────────────────────────────
        buf = BytesIO()
        df_tab[colunas].to_excel(buf, index=False)
        st.download_button(
            label="⬇️ Exportar tabela filtrada (.xlsx)",
            data=buf.getvalue(),
            file_name="inventario_filtrado.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
        )

else:
    st.error(f"❌ Não foi possível carregar os dados. Erro: {erro}")
    st.info("Verifique se o link do OneDrive está com permissão pública ou de download direto.")
