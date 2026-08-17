import streamlit as st
import pandas as pd
import plotly.graph_objects as go
from io import BytesIO


# --- LOGIN PADRÃO ---
if "autenticado" not in st.session_state:
    st.session_state.autenticado = False

if not st.session_state.autenticado:
    st.title("🔒 Login")
    usuario = st.text_input("Usuário")
    senha = st.text_input("Senha", type="password")

    if st.button("Entrar"):
        credenciais = st.secrets.get("credenciais", {})
        dados_usuario = credenciais.get(usuario)

        if dados_usuario and senha == dados_usuario.get("senha"):
            st.session_state.autenticado = True
            st.session_state.usuario_logado = usuario
            st.rerun()
        else:
            st.error("Usuário ou senha inválidos.")

    st.stop()
# --- FIM LOGIN ---



# ─────────────────────────────────────────────
# 1. CONFIGURAÇÃO DA PÁGINA
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="TECADI - Mapa de Calor de Picking",
    page_icon="🔥",
    layout="wide",
)

# ─────────────────────────────────────────────
# 2. IDENTIDADE VISUAL TECADI
# ─────────────────────────────────────────────
AZUL_ESCURO       = "#133A68"
AZUL_TECADI       = "#1D569B"
AZUL_CLARO_TECADI = "#009FE3"
CINZA_FUNDO       = "#F8FAFC"

st.markdown(f"""
<style>
.stApp {{ background-color: #FFFFFF; }}
.dash-header {{ border-left: 10px solid {AZUL_TECADI}; padding-left: 20px; margin-bottom: 20px; }}
.dash-title  {{ color: {AZUL_ESCURO}; font-size: 36px !important; font-weight: 800 !important; }}
.dash-sub    {{ color: #64748B; font-size: 15px !important; margin-top: -10px; }}
.info-box    {{
    background: {CINZA_FUNDO}; border: 1px solid #E2E8F0;
    border-radius: 10px; padding: 14px 18px; margin-bottom: 16px;
    font-size: 13px; color: #475569;
}}

[data-testid="stSidebar"] {{
    background: linear-gradient(180deg, {AZUL_ESCURO} 0%, {AZUL_TECADI} 100%);
}}
.sidebar-label {{
    color: white !important; font-size: 0.78rem !important;
    font-weight: 700 !important; margin-top: 18px; margin-bottom: 6px;
    display: block; letter-spacing: 0.05em;
}}
[data-testid="stSidebar"] label p {{ color: white !important; }}
[data-testid="stSidebar"] * {{ outline: none !important; box-shadow: none !important; }}

div[data-testid="stMetric"] {{
    background-color: {CINZA_FUNDO} !important;
    border: 1px solid #E2E8F0 !important;
    padding: 15px !important; border-radius: 12px !important;
    box-shadow: 0 2px 4px rgba(0,0,0,0.05) !important;
    transition: all 0.3s ease !important;
}}
div[data-testid="stMetric"]:hover {{
    transform: translateY(-4px) !important;
    border-color: {AZUL_CLARO_TECADI} !important;
}}
div[data-testid="stMetric"] label p {{
    color: {AZUL_ESCURO} !important; font-size: 14px !important; font-weight: 600 !important;
}}
div[data-testid="stMetric"] div[data-testid="stMetricValue"] {{
    color: {AZUL_TECADI} !important; font-size: 26px !important; font-weight: 800 !important;
}}
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# 3. HELPERS
# ─────────────────────────────────────────────
def fmt_br(v):
    return f"{v:,.0f}".replace(",", ".")


def decode_localizacao(loc: str):
    """
    Decodifica endereço no padrão Kardex TECADI:
      RRR PP NN XXXXX[sufixo]
      Ex: 01B050221244  →  Rua=01B | Prédio=05 | Nível=02(Alto) / 01(Baixo)
          08A180128419P →  Rua=08A | Prédio=18 | Nível=01(Baixo)
    Retorna dict ou None se não reconhecido.
    """
    s = str(loc).strip()
    # Padrão mínimo: 2 dígitos + A/B + 2 dígitos (prédio) + 2 dígitos (nível)
    if len(s) < 7:
        return None
    if not (s[0:2].isdigit() and s[2] in ("A", "B")):
        return None
    rua    = s[0:3]
    predio = s[3:5]
    nivel_raw = s[5:7]
    nivel  = "BAIXO" if nivel_raw == "01" else "ALTO"
    return dict(rua=rua, predio=predio, nivel=nivel, raw=s)


# ─────────────────────────────────────────────
# 4. CARREGAMENTO E PROCESSAMENTO
# ─────────────────────────────────────────────
@st.cache_data(show_spinner="Processando arquivo…")
def processar(file_bytes: bytes) -> tuple[pd.DataFrame, dict]:
    df_raw = pd.read_excel(BytesIO(file_bytes))

    # Apenas movimentos de SAÍDA (apanha do endereço físico)
    df = df_raw[df_raw["Tipo Mov"] == "SAIDA"].copy()

    # Garantir que Localizacao existe
    if "Localizacao" not in df.columns:
        raise ValueError("Coluna 'Localizacao' não encontrada no arquivo.")

    df = df[df["Localizacao"].notna()].copy()

    # Decodificar apenas endereços físicos válidos
    decoded = df["Localizacao"].apply(decode_localizacao)
    df = df[decoded.notna()].copy()
    df["Rua"]    = decoded[decoded.notna()].apply(lambda x: x["rua"])
    df["Predio"] = decoded[decoded.notna()].apply(lambda x: x["predio"])
    df["Nivel"]  = decoded[decoded.notna()].apply(lambda x: x["nivel"])

    # Converter Data
    df["Data"] = pd.to_datetime(df["Data"], dayfirst=True, errors="coerce")

    # Classificar estrutura
    def classif(loc):
        s = str(loc).strip()
        if len(s) == 13 and s[-1].isalpha(): return "FLOWRACK"
        if len(s) == 12 and s[-1].isdigit(): return "PICKING"
        return "OUTROS"
    df["Estrutura"] = df["Localizacao"].apply(classif)

    # Deduplicar: 1 registro por endereço + data + tarefa + usuário
    chave = [c for c in ["Localizacao", "Rua", "Predio", "Nivel", "Estrutura", "Data", "Tarefa", "Usuario"] if c in df.columns]
    df = df.drop_duplicates(subset=chave)

    # Contagem de picks por endereço
    df_picks = (
        df.groupby(["Localizacao", "Rua", "Predio", "Nivel", "Estrutura"])
        .size()
        .reset_index(name="Picks")
    )

    meta = dict(
        total_picks=int(df_picks["Picks"].sum()),
        enderecos=int(df_picks["Localizacao"].nunique()),
        predios=sorted(df_picks["Predio"].unique().tolist()),
        ruas=sorted(df_picks["Rua"].unique().tolist()),
        niveis=sorted(df_picks["Nivel"].unique().tolist()),
        estruturas=sorted(df_picks["Estrutura"].unique().tolist()),
        operadores=int(df["Usuario"].nunique()) if "Usuario" in df.columns else 0,
        datas=(df["Data"].min(), df["Data"].max()),
        df_full=df,
    )

    return df_picks, meta


# ─────────────────────────────────────────────
# 5. SIDEBAR
# ─────────────────────────────────────────────
with st.sidebar:
    st.image(
        "https://tecadi.com.br/wp-content/uploads/2024/01/LOGO-HORIZONTAL_BRANCA_p.png.webp",
        width=200,
    )
    st.markdown("---")
    st.markdown('<span class="sidebar-label">📂 ARQUIVO KARDEX (Excel)</span>', unsafe_allow_html=True)
    uploaded = st.file_uploader("Upload do Excel (.xlsx)", type=["xlsx", "xls"], label_visibility="collapsed")

df_picks = None
meta     = None

if uploaded:
    try:
        df_picks, meta = processar(uploaded.read())
    except Exception as e:
        st.error(f"Erro ao processar o arquivo: {e}")

# Filtros dinâmicos (aparecem após upload)
filtro_predio    = []
filtro_rua       = []
filtro_nivel     = []
filtro_estrutura = []

if meta:
    with st.sidebar:
        st.markdown("---")
        st.markdown('<span class="sidebar-label">📦 FILTRO: ESTRUTURA</span>', unsafe_allow_html=True)
        filtro_estrutura = st.multiselect("Estrutura", options=meta["estruturas"], label_visibility="collapsed")

        st.markdown('<span class="sidebar-label">🏗️ FILTRO: PRÉDIO</span>', unsafe_allow_html=True)
        filtro_predio = st.multiselect("Prédio", options=meta["predios"], label_visibility="collapsed")

        st.markdown('<span class="sidebar-label">🛤️ FILTRO: RUA</span>', unsafe_allow_html=True)
        filtro_rua = st.multiselect("Rua", options=meta["ruas"], label_visibility="collapsed")

        st.markdown('<span class="sidebar-label">⬆️ FILTRO: NÍVEL</span>', unsafe_allow_html=True)
        filtro_nivel = st.multiselect("Nível", options=meta["niveis"], label_visibility="collapsed")


# ─────────────────────────────────────────────
# 6. CABEÇALHO
# ─────────────────────────────────────────────
st.markdown(
    '<div class="dash-header">'
    '<div class="dash-title">🔥 Mapa de Calor — Picking por Endereço</div>'
    '<div class="dash-sub">Incidência de apanha por posição física do armazém · Fonte: Kardex</div>'
    "</div>",
    unsafe_allow_html=True,
)

if df_picks is None:
    st.markdown(
        '<div class="info-box">'
        '👈 <strong>Faça o upload do arquivo Kardex (.xlsx)</strong> na barra lateral para iniciar a análise.<br>'
        'O sistema processa automaticamente: filtra movimentos de <strong>SAÍDA</strong>, '
        'decodifica os endereços físicos e monta o mapa de calor por posição.'
        "</div>",
        unsafe_allow_html=True,
    )
    st.stop()


# ─────────────────────────────────────────────
# 7. APLICAR FILTROS
# ─────────────────────────────────────────────
df_f = df_picks.copy()
if filtro_estrutura: df_f = df_f[df_f["Estrutura"].isin(filtro_estrutura)]
if filtro_predio:    df_f = df_f[df_f["Predio"].isin(filtro_predio)]
if filtro_rua:       df_f = df_f[df_f["Rua"].isin(filtro_rua)]
if filtro_nivel:     df_f = df_f[df_f["Nivel"].isin(filtro_nivel)]


# ─────────────────────────────────────────────
# 8. MÉTRICAS
# ─────────────────────────────────────────────
m1, m2, m3, m4, m5 = st.columns(5)
m1.metric("Total de Picks",         fmt_br(df_f["Picks"].sum()))
m2.metric("Endereços Únicos",       fmt_br(df_f["Localizacao"].nunique()))
m3.metric("Prédios",                fmt_br(df_f["Predio"].nunique()))
m4.metric("Ruas",                   fmt_br(df_f["Rua"].nunique()))
m5.metric("Média Picks / Endereço", f"{df_f['Picks'].mean():.1f}")

st.divider()


# ─────────────────────────────────────────────
# 9. HEATMAP PRINCIPAL
# ─────────────────────────────────────────────
st.subheader("📍 Mapa de Calor — Todos os Endereços Individualmente")
st.caption("Eixo X: Rua + Nível | Eixo Y: Prédio | Célula: Localização única com contagem de picks")

# Eixos:
#   X → Rua + Nível  (ex: "01B | BAIXO", "01B | ALTO")
#   Y → Prédio       (ex: "Pred 01")
# Cada célula = 1 endereço físico único (a posição é implícita no eixo)
# Para manter cada endereço individual precisamos do endereço completo no hover.

# Agrupa rua base (ex: "01") para inserir coluna separadora entre ruas diferentes
df_f["Eixo_X"] = df_f["Rua"] + " | " + df_f["Nivel"]
df_f["Rua_base"] = df_f["Rua"].str[:2]  # "01", "02", ...
df_f["Eixo_Y"] = "Pred " + df_f["Predio"]

# Pivot: pode haver mais de 1 endereço em Rua+Nível+Prédio → soma os picks
pivot = (
    df_f.pivot_table(index="Eixo_Y", columns="Eixo_X", values="Picks", aggfunc="sum")
    .fillna(0)
)

# Ordenar eixos
pivot = pivot.sort_index()
pivot = pivot[sorted(pivot.columns)]

# Inserir coluna separadora entre o lado A e B da mesma rua (ex: 02A | ALTO → 02B | BAIXO)
cols_ordenadas = sorted(pivot.columns)
cols_com_sep = []
rua_ant = None
for col in cols_ordenadas:
    rua_atual = col[:3]  # "01B", "02A", "02B"...
    num_atual = col[:2]  # "01", "02"...
    num_ant   = rua_ant[:2] if rua_ant else None
    # Separa quando o NÚMERO é igual mas a LETRA mudou (A→B = meio da rua)
    if rua_ant and num_atual == num_ant and rua_atual != rua_ant:
        sep_key = f" | {num_atual} | "
        cols_com_sep.append(sep_key)
        pivot[sep_key] = float("nan")
    cols_com_sep.append(col)
    rua_ant = rua_atual
pivot = pivot[cols_com_sep]

z      = pivot.values.tolist()
x_labs = list(pivot.columns)
y_labs = list(pivot.index)

text_vals = [
    [fmt_br(v) if v > 0 else "" for v in row]
    for row in z
]

fig = go.Figure(
    go.Heatmap(
        z=z,
        x=x_labs,
        y=y_labs,
        text=text_vals,
        texttemplate="%{text}",
        textfont=dict(size=9, color="white"),
        colorscale=[
            [0.00, "#EBF5FF"],
            [0.20, AZUL_CLARO_TECADI],
            [0.55, AZUL_TECADI],
            [0.80, AZUL_ESCURO],
            [1.00, "#FF2D00"],
        ],
        colorbar=dict(title=dict(text="Picks", side="right"), thickness=14, len=0.8),
        hovertemplate=(
            "<b>%{y}</b><br>"
            "Posição: %{x}<br>"
            "Picks: %{z:,.0f}<extra></extra>"
        ),
    )
)

altura = max(500, len(y_labs) * 28)

fig.update_layout(
    plot_bgcolor="white",
    paper_bgcolor="white",
    margin=dict(t=20, b=100, l=80, r=20),
    height=altura,
    xaxis=dict(tickangle=-45, tickfont=dict(size=10), showgrid=False),
    yaxis=dict(tickfont=dict(size=10), showgrid=False, autorange="reversed"),
)

st.plotly_chart(fig, use_container_width=True)


# ─────────────────────────────────────────────
# 10. HEATMAP DETALHADO (por endereço completo)
# ─────────────────────────────────────────────
with st.expander("🔎 Ver heatmap granular — endereço completo por prédio", expanded=False):
    st.caption("Cada coluna = localização completa | Eixo Y = Prédio")

    df_gran = df_f.copy()
    df_gran["Eixo_Y2"] = "Pred " + df_gran["Predio"]

    pivot2 = (
        df_gran.pivot_table(index="Eixo_Y2", columns="Localizacao", values="Picks", aggfunc="sum")
        .fillna(0)
    )
    pivot2 = pivot2.sort_index()
    pivot2 = pivot2[sorted(pivot2.columns)]

    z2      = pivot2.values.tolist()
    x2_labs = list(pivot2.columns)
    y2_labs = list(pivot2.index)

    text2 = [
        [fmt_br(v) if v > 0 else "" for v in row]
        for row in z2
    ]

    fig2 = go.Figure(
        go.Heatmap(
            z=z2, x=x2_labs, y=y2_labs,
            text=text2, texttemplate="%{text}",
            textfont=dict(size=7),
            colorscale=[
                [0.00, "#EBF5FF"],
                [0.20, AZUL_CLARO_TECADI],
                [0.55, AZUL_TECADI],
                [0.80, AZUL_ESCURO],
                [1.00, "#FF2D00"],
            ],
            colorbar=dict(title=dict(text="Picks", side="right"), thickness=12, len=0.7),
            hovertemplate="<b>%{y}</b><br>Endereço: %{x}<br>Picks: %{z}<extra></extra>",
        )
    )
    fig2.update_layout(
        height=max(400, len(y2_labs) * 25),
        plot_bgcolor="white", paper_bgcolor="white",
        margin=dict(t=10, b=130, l=80, r=20),
        xaxis=dict(tickangle=-70, tickfont=dict(size=7), showgrid=False),
        yaxis=dict(tickfont=dict(size=10), showgrid=False, autorange="reversed"),
    )
    st.plotly_chart(fig2, use_container_width=True)


# ─────────────────────────────────────────────
# 11. RANKINGS
# ─────────────────────────────────────────────
st.divider()
col_top, col_low = st.columns(2)

with col_top:
    st.subheader("🏆 Top 20 Endereços Mais Apanhados")
    top20 = df_f.nlargest(20, "Picks")[["Localizacao", "Rua", "Predio", "Nivel", "Picks"]]
    fig_t = go.Figure(go.Bar(
        x=top20["Picks"], y=top20["Localizacao"],
        orientation="h",
        marker_color=AZUL_TECADI,
        text=top20["Picks"].apply(fmt_br),
        textposition="outside",
    ))
    fig_t.update_layout(
        height=520, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=10, b=10, l=10, r=60),
        yaxis=dict(categoryorder="total ascending", tickfont=dict(size=10)),
        xaxis=dict(showgrid=True, gridcolor="#F1F5F9"),
    )
    st.plotly_chart(fig_t, use_container_width=True)

with col_low:
    st.subheader("🧊 Top 20 Endereços Menos Apanhados")
    low20 = df_f[df_f["Picks"] > 0].nsmallest(20, "Picks")[["Localizacao", "Rua", "Predio", "Nivel", "Picks"]]
    fig_l = go.Figure(go.Bar(
        x=low20["Picks"], y=low20["Localizacao"],
        orientation="h",
        marker_color=AZUL_CLARO_TECADI,
        text=low20["Picks"].apply(fmt_br),
        textposition="outside",
    ))
    fig_l.update_layout(
        height=520, plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(t=10, b=10, l=10, r=60),
        yaxis=dict(categoryorder="total descending", tickfont=dict(size=10)),
        xaxis=dict(showgrid=True, gridcolor="#F1F5F9"),
    )
    st.plotly_chart(fig_l, use_container_width=True)


# ─────────────────────────────────────────────
# 12. TABELA DETALHADA
# ─────────────────────────────────────────────
st.divider()
st.subheader("🔍 Detalhamento por Endereço")

busca = st.text_input("Buscar endereço, rua ou nível:", placeholder="Ex: 01B  |  ALTO  |  Pred 05")
df_tab = df_f.copy()
if busca:
    mask = (
        df_tab["Localizacao"].str.contains(busca, case=False) |
        df_tab["Rua"].str.contains(busca, case=False) |
        df_tab["Nivel"].str.contains(busca, case=False) |
        df_tab["Predio"].str.contains(busca, case=False)
    )
    df_tab = df_tab[mask]

st.dataframe(
    df_tab[["Localizacao", "Predio", "Rua", "Nivel", "Picks"]]
    .sort_values("Picks", ascending=False)
    .reset_index(drop=True),
    use_container_width=True,
    hide_index=True,
)

st.caption(f"TECADI · Mapa de Calor de Picking · Fase 1 — Visualização por Endereço · {fmt_br(len(df_tab))} endereços exibidos")
