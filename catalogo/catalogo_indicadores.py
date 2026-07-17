import streamlit as st

# Código do seu desenho convertido em string segura Base64 (Verde Limão)
favicon_base64 = "data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCA1MTIgNTEyIj48cGF0aCBmaWxsPSIjMzJDRDMyIiBkPSJNNDgwIDE2MGMwLTE0LjgtNS4zLTI4LjQtMTQuMS0zOS4xbDMyLjUtMzIuNWM5LjQtOS40IDkuNC0yNC42IDAtMzMuOXMtMjQuNi05LjQtMzMuOSAwbC0zMi41IDMyLjVDNDIxLjQgNzcuMyA0MDcuOCA3MiAzOTMgNzJjLTMwLjkgMC01NiAyNS4xLTU2IDU2Yy0wIDEwLjkgMy4xIDIxLjEgOC41IDI5LjdsLTQ3LjggNDcuOEMyODQuMSAyMDEuMSAyNzAuMiAxOTggMjU2IDE5OHMtMjguMSAzLjEtNDEuNyA3LjVsLTQ3LjgtNDcuOGM1LjQtOC42IDguNS0xOC44IDguNS0yOS43YzAtMzAuOS0yNS4xLTYwLTU2LTYwYy0xNC44IDAtMjguNCA1LjMtMzkuMSAxNC4xTDQ3LjQgNTMuOUMzOCA0NC41IDIyLjggNDQuNSAxMy41IDUzLjlzLTkuNCAyNC42IDAgMzMuOWwzMi41IDMyLjVDMTcuMyAxMzEuMSAxMiAxNDQuNyAxMiAxNTkuNWMwIDI2LjIgMTggNDguMiA0Mi4yIDU0LjNsLTIuNCAxMmMtNC45IDI0LjQgNy40IDQ5LjMgMjkuMyA1OS4xYy3LjcgMy40IDE2IDUuMSAyNC4zIDUuMWMxNSAwIDI5LjYtNS42IDQwLjctMTYuMWMxNi4zLTE1LjQgMjAuMy0zOS42IDEwLTU5LjlsMTItMi40YzYuMSAyNC4yIDI4LjEgNDIuMiA1NC4zIDQyLjljMS43IDAgMy4zLS4xIDUtLjJ2MzQuNGMtMjIuMyA4LTM4LjMgMjkuMy0zOC4zIDU0LjRjMCAxNC44IDUuMyAyOC40IDE0LjEgMzkuMWwtMzIuNSAzMi41Yy05LjQgOS40LTkuNCAyNC42IDAgMzMuOXMyNC42IDkuNCAzMy45IDBsMzIuNS0zMi41YzEwLjcgOC44IDI0LjMgMTQuMSAzOS4xIDE0LjFjMzAuOSAwIDU2LTI1LjEgNTYtNTZjMC0xMC45LTMuMS0yMS4xLTguNS0yOS43bDQ3LjgtNDcuOGMxMy42IDQuNCAyNy41IDcuNSA0MS43IDcuNXMyOC4xLTMuMSA0MS43LTcuNWw0Ny44IDQ3LjhjLTUuNCA4LjYtOC41IDE4LjgtOC41IDI5LjdjMCAzMC45IDI1LjEgNTYgNTYgNTZjMTQuOCAwIDI4LjQtNS4zIDM5LjEtMTQuMWwzMi41IDMyLjVjOS40IDkuNCAyNC42IDkuNCAzMy45IDBzOS40LTI0LjYgMC0zMy45bC0zMi41LTMyLjVjOC44LTEwLjcgMTQuMS0yNC4zIDE0LjEtMzkuMWMwLTI1LjEtMTYtNDYuNC0zOC4zLTU0LjR2LTM0LjRjMS43IC4xIDMuMyAuMiA1IC4yYzI2LjIgMCA0OC4yLTE4IDU0LjMtNDIuMmwxMiAyLjRjLTEwLjMgMTkuNi02LjMgNDMuOCAxMCA1OS4yYzExLjEgMTAuNSAyNS43IDE2LjEgNDAuNyAxNi4xYy4zIDAgMTYuNi0xLjcgMjQuMy01LjFjMjEuOS05LjggMzQuMi0zNC43IDI5LjMtNTkuMWwtMi40LTEyYzI0LjItNi4xIDQyLjItMjguMSA0Mi4yLTU0LjNjMC0xNy42LTE0LjQtMzItMzItMzJzLTMyIDE0LjQtMzIgMzJjMCAyNi4yIDE4IDQ4LjIgNDIuMiA1NC4zbC0yLjQgMTJ6bTMzLjUtMTQuMmMtMy4zIDAtNi40LTEuMy04LjgtMy41bC0yMS43LTE0Yy02LjQtNC44LTcuNy0xMy44LTIuOS0yMC4yYzQuOC02LjQgMTMuOC03LjcgMjAuMi0yLjlsMjAuNCAxNS4zYzYuNCA0LjggNy43IDEzLjggMi45IDIwLjJjLTIuNCAzLjItNi4xIDUuMS0xMC4x behavioralIDUuMXpNMzYxIDEyOGMwIDE3LjYtMTQuNCAzMi0zMiAzMnMtMzItMTQuNC0zMi0zMnMxNC40LTMyIDMyLTMyczMyIDE0LjQgMzIgMzJ6bS0yNTIuMiA3OC4zYy0yLjQgMi4yLTUuNSAzLjUtOC44IDMuNWMtNCAwLTcuNy0xLjktMTAuMS01LjFjLTQuOC02LjQtMy41LTE1LjQgMi45LTIwLjJsMjAuNC0xNS4zYzYuNC00LjggMTUuNC0zLjUgMjAuMiAyLjljNC44IDYuNCAzLjUgMTUuNC0yLjkgMjAuMmwtMjEuNyAxNHptMTMzLjIgMTIxYzAgMTtuNi0xNC40IDMyLTMyIDMycy0zMi0xNC40LTMyLTMyczE0LjQtMzIgMzItMzJzMzIgMTQuNCAzMiAzMnptMzQuNC05Ni4xYy0xNC4yIDMuMS0yOC45IDQuNy00My44IDQuN3MtMjkuNi0xLjYtNDMuOC00LjdWMjI5YzE0LjIgMi40IDI4LjggMy43IDQzLjggMy43czI5LjYtMS4yIDQzLjgtMy43djM0LjR6bTMzLjQtMjQuOWMtMjMuNyA4LTUxLjUgMTIuMy04MS4yIDEyLjNzLTU3LjUtNC4zLTgxLjItMTIuM3YtMjMuMmMyMi41IDguMSA0OS45IDEyLjYgNzkuMiAxMi42YzEuNyAwIDMuMy0uMSA1LS4yYzEuNC4xIDIuOC4yIDQuMi4yYzI5LjMgMCA1Ni43LTQuNSA3OS4yLTEyLjN2MjMuMnptNC44LTQ4LjFjMCAyNC4yLTM3LjEgNDQtODYgNDRzLTg2LTE5LjgtODYtNDRzMzcuMS00NCA4Ni00NHM4NiAxOS44IDg2IDQ0eiIvPjwvc3ZnPg=="

# 1. Configuração da Página
st.set_page_config(
    page_title="TECADI - Hub Acuracidade",
    page_icon=favicon_base64,
    layout="wide"
)

# 2. REMOÇÃO DE BRANDING E ESTILIZAÇÃO
st.markdown("""
    <style>
    /* IMPORTAÇÃO DO FONT AWESOME (Ícones Personalizados) */
    @import url('https://cdnjs.cloudflare.com/ajax/libs/font-awesome/6.4.0/css/all.min.css');

    /* Seção de Ocultar Elementos (O que estava nos seus dois blocos) */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}
    header {visibility: hidden;}
    
    button[kind="header"] {
        display: none;
    }
    
    [data-testid="manage-app-button"] {
        display: none !important;
    }

    div[data-testid="stStatusWidget"] {display: none;}
    .stDeployButton {display: none;}
    [data-testid="stToolbar"] {display: none;}
    button[title="View source on GitHub"] {display: none;}
    [data-testid="stDecoration"] {display: none;}

    ._terminalButton_rix23_138 {
        display: none !important;
    }
    ._profileImage_gzau3_78 _darkThemeShadow_gzau3_91 {
       display: none !important;
    }

    [class*="managedApp"] {
        display: none !important;
    }
    .stAppDeployButton {
        display: none !important;
    }
    
    /* Esconde qualquer botão fixo no canto inferior direito */
    div[style*="position: fixed"] button {
        display: none !important;
    }

    /* ESTILO NETFLIX CORPORATIVO */
    .stApp {
        background-color: #050C16;
        font-family: 'Helvetica Neue', Helvetica, Arial, sans-serif;
    }
    
    /* REDUÇÃO DO HEADER */
    [data-testid="stMainBlockContainer"] {
        padding-top: 2rem !important;
    }
    
    .logo-container { 
        padding: 0px; 
        display: flex;
        align-items: center;
        height: 100%;
    }

    .hero-title {
        color: #009FE3; 
        font-size: 40px;
        font-weight: 700;
        margin-top: 0px;
        margin-bottom: 0px;
        letter-spacing: -1px;
        line-height: 1.1;
    }
    
    .hero-subtitle {
        color: white;
        font-size: 14px;
        font-weight: 500;
        margin-top: 5px;
        margin-bottom: 0px;
        text-transform: uppercase;
        letter-spacing: 2px;
        opacity: 0.8;
    }

    /* Títulos maiores e mais espaçamento entre categorias */
    .category-container {
        margin-top: 50px;
        margin-bottom: 20px;
        border-bottom: 1px solid #102A45;
        padding-bottom: 15px;
    }

    .category-title {
        color: #FFFFFF;
        font-size: 1.6rem; 
        font-weight: 700;
        margin: 0px;
        border-left: 5px solid #009FE3;
        padding-left: 15px;
    }

    /* Cards 15% menores */
    .netflix-card {
        background-color: #0B1E33;
        border-radius: 8px;
        padding: 0px;
        transition: transform 0.4s ease, border-color 0.4s ease;
        border: 1px solid #1D569B;
        overflow: hidden;
        height: 205px; 
        display: flex;
        flex-direction: column;
        position: relative; 
    }

    .full-card-link {
        position: absolute;
        width: 100%;
        height: 100%;
        top: 0;
        left: 0;
        text-decoration: none;
        z-index: 10;
    }

    .netflix-card:hover {
        transform: scale(1.05);
        border-color: #009FE3;
        box-shadow: 0 10px 20px rgba(0, 159, 227, 0.3);
    }

    /* Banner proporcional ao novo tamanho do card */
    .card-banner {
        height: 80px; 
        background: linear-gradient(135deg, #133A68 0%, #1D569B 100%);
        display: flex;
        align-items: center;
        justify-content: center;
        font-size: 32px; 
    }

    .card-content {
        padding: 15px; 
        flex-grow: 1;
        display: flex;
        flex-direction: column;
        justify-content: center;
    }

    .card-title-text {
        color: white;
        font-size: 18px; 
        font-weight: 700;
        margin-bottom: 6px;
    }

    .card-desc {
        color: #A0AEC0;
        font-size: 13px;
        line-height: 1.3;
    }

    .footer {
        margin-top: 80px;
        padding: 30px;
        border-top: 1px solid #1D569B;
        color: #4A5568;
        font-size: 12px;
        text-align: left;
    }
    </style>
""", unsafe_allow_html=True)

# 3. Header Principal Compacto e Alinhado Lado a Lado
col_logo, col_title = st.columns([1, 4])

with col_logo:
    st.markdown('<div class="logo-container">', unsafe_allow_html=True)
    st.image("https://tecadi.com.br/wp-content/uploads/2024/01/LOGO-HORIZONTAL_BRANCA_p.png.webp", width=160)
    st.markdown('</div>', unsafe_allow_html=True)

with col_title:
    st.markdown('''
        <div style="display: flex; align-items: baseline; gap: 20px; flex-wrap: wrap;">
            <h1 class="hero-title" style="margin: 0;">Hub Acuracidade</h1>
            <p class="hero-subtitle" style="margin: 0; white-space: nowrap;">Gestão de Dashboards • Inteligência de Dados</p>
        </div>
    ''', unsafe_allow_html=True)


# ================= CATEGORIA: GERAL =================
st.markdown('<div class="category-container"><p class="category-title">Geral</p></div>', unsafe_allow_html=True)

col_g1, col_g2, col_g3, col_g4, col_g5 = st.columns(5)

with col_g1:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://acuracidade-drones-e-baterias.streamlit.app/" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-battery-three-quarters" style="color: #A2E3A2;"></i></div>
            <div class="card-content">
                <div class="card-title-text">Drones e Baterias</div>
                <div class="card-desc">Controle de ciclos, inventários aéreos e autonomia de equipamentos.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

with col_g2:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://acuracidade-report-diario.streamlit.app/" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-calendar-check" style="color: #A9D6E5;"></i></div>
            <div class="card-content">
                <div class="card-title-text">Report Diário</div>
                <div class="card-desc">Resumo e fechamento diário dos principais indicadores de inventário.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

with col_g3:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://pendencias-wms-fenix.streamlit.app/" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-triangle-exclamation" style="color: #FCD34D;"></i></div>
            <div class="card-content">
                <div class="card-title-text">Pendências WMS Fênix</div>
                <div class="card-desc">Monitoramento de travas sistêmicas e divergências no WMS Fênix.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)


# ================= CATEGORIA: CLIENTE ZEN =================
st.markdown('<div class="category-container"><p class="category-title">Cliente ZEN</p></div>', unsafe_allow_html=True)

col1, col2, col3, col4, col5 = st.columns(5)

with col1:
    st.markdown(f"""
        <div class="netflix-card">
            <a href="https://acuracidade-zen-cortes-de-pedido.streamlit.app/" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-scissors" style="color: #FFAAA6;"></i></div>
            <div class="card-content">
                <div class="card-title-text">Cortes de Pedido</div>
                <div class="card-desc">Análise crítica de rupturas e perdas financeiras operacionais.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

with col2:
    st.markdown(f"""
        <div class="netflix-card">
            <a href="https://acuracidade-zen-ajuste-de-inventario.streamlit.app/" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-crosshairs" style="color: #98DDCA;"></i></div>
            <div class="card-content">
                <div class="card-title-text">Acuracidade de Estoque</div>
                <div class="card-desc">Balanço de inventário, sobras, faltas e ajustes sistêmicos.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

with col3:
    st.markdown(f"""
        <div class="netflix-card">
            <a href="https://acuracidade-zen-pulos.streamlit.app/" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-arrows-split-up-and-left" style="color: #D6A2E8;"></i></div>
            <div class="card-content">
                <div class="card-title-text">Análise de Pulos</div>
                <div class="card-desc">Monitoramento de produtividade e recorrência de endereços (Pulos Reais).</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

with col4:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://picking-abc-zen.streamlit.app/" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-fire-flame-curved" style="color: #FF8B94;"></i></div>
            <div class="card-content">
                <div class="card-title-text">Picking ABC</div>
                <div class="card-desc">Mapa de calor, curva ABC e análise de produtividade dos endereços.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

with col5:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://operacional-zen-acompanhamento.streamlit.app/" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-chart-simple" style="color: #A8E6CF;"></i></div>
            <div class="card-content">
                <div class="card-title-text">Operacional</div>
                <div class="card-desc">Acompanhamento operacional e indicadores de performance diária.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)


# ================= CATEGORIA: SESTINI =================
st.markdown('<div class="category-container"><p class="category-title">Sestini</p></div>', unsafe_allow_html=True)

col_s1, col_s2, col_s3, col_s4, col_s5 = st.columns(5)

with col_s1:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://acuracidade-sestini-pulos.streamlit.app/" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-suitcase-rolling" style="color: #FFD3B6;"></i></div>
            <div class="card-content">
                <div class="card-title-text">Sestini Pulos</div>
                <div class="card-desc">Auditoria e controle de inconsistências de picking para o cliente Sestini.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)


# ================= CATEGORIA: CHAMADOS & OPERAÇÃO =================
st.markdown('<div class="category-container"><p class="category-title">Chamados & Operação</p></div>', unsafe_allow_html=True)

col_ch1, col_ch2, col_ch3, col_ch4, col_ch5 = st.columns(5)

with col_ch1:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://app.capydesk.com.br/tickets?status=open%2Cpending%2Cin_progress&myGroup=true" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-headset" style="color: #B39DDB;"></i></div>
            <div class="card-content">
                <div class="card-title-text">CAPYDESK</div>
                <div class="card-desc">Plataforma de chamados e suporte para acompanhamento das filas e tickets ativos.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

with col_ch2:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://logi360.tecadi.com.br/checklist/forms" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-camera-retro" style="color: #81D4FA;"></i></div>
            <div class="card-content">
                <div class="card-title-text">LOGI360</div>
                <div class="card-desc">Aplicativo de registros fotográficos, vistorias e checklists operacionais.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

with col_ch3:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://logi360.tecadi.com.br/hey-people/feed" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-users" style="color: #F48FB1;"></i></div>
            <div class="card-content">
                <div class="card-title-text">HEY PEOPLE</div>
                <div class="card-desc">Plataforma interna e rede social corporativa para engajamento e comunicação da equipe.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)


# ================= CATEGORIA: SISTEMAS INTEGRADOS =================
st.markdown('<div class="category-container"><p class="category-title">Sistemas Integrados</p></div>', unsafe_allow_html=True)

col_sis1, col_sis2, col_sis3, col_sis4, col_sis5 = st.columns(5)

with col_sis1:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://fenix.tecadilabs.com.br/dashboard" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-brands fa-phoenix-squadron" style="color: #FFCC80;"></i></div>
            <div class="card-content">
                <div class="card-title-text">WMS Fênix</div>
                <div class="card-desc">Nosso WMS interno. Gestão completa, movimentação e posições do estoque em tempo real.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)
    
with col_sis2:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://tecadiarmazens163322.protheus.cloudtotvs.com.br:4010/webapp/index.html" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-scale-balanced" style="color: #90A4AE;"></i></div>
            <div class="card-content">
                <div class="card-title-text">TOTVS ERP/WMS</div>
                <div class="card-desc">Controle administrativo, faturamento, e gestão de processos fiscais e operacionais padrão.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)    

with col_sis3:
    st.markdown("""
        <div class="netflix-card">
            <a href="http://cldtotvsbi:16020/bi/login.jsp" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-chart-line" style="color: #C5E1A5;"></i></div>
            <div class="card-content">
                <div class="card-title-text">TOTVS BI</div>
                <div class="card-desc">Plataforma oficial TOTVS para consultas corporativas e indicadores estratégicos.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

with col_sis4:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://app.qualitysin.com/login" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-award" style="color: #FFF59D;"></i></div>
            <div class="card-content">
                <div class="card-title-text">QUALITYSIN</div>
                <div class="card-desc">Portal dedicado à gestão de qualidade, auditorias e conformidade interna.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)


# ================= CATEGORIA: TREINAMENTO & CONTEÚDO =================
st.markdown('<div class="category-container"><p class="category-title">Treinamento & Conteúdo</p></div>', unsafe_allow_html=True)

col_tr1, col_tr2, col_tr3, col_tr4, col_tr5 = st.columns(5)

with col_tr1:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://eadtecadi.cavex.com.br/login/index.php" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-graduation-cap" style="color: #FFAB91;"></i></div>
            <div class="card-content">
                <div class="card-title-text">TE.UNI</div>
                <div class="card-desc">Plataforma corporativa de treinamentos integrados.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

with col_tr2:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://wiki.tecadi.com.br/pt-br/Releases/Protheus/3-36-0" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-book-open" style="color: #80CBC4;"></i></div>
            <div class="card-content">
                <div class="card-title-text">TECADI WIKI</div>
                <div class="card-desc">Base de conhecimento, documentações técnicas e releases do sistema Protheus.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)


# ================= CATEGORIA: ONEDRIVE FILIAIS =================
st.markdown('<div class="category-container"><p class="category-title">Arquivos OneDrive por Filial</p></div>', unsafe_allow_html=True)

col_o1, col_o2, col_o3, col_o4, col_o5 = st.columns(5)

with col_o1:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://tecadi-my.sharepoint.com/:f:/g/personal/luis_avila_tecadi_com_br/IgAa2UfMzSwxSrWjolaTgxnvAUyfXekLj24XgfL7BjWFv1Q?e=lsxIbU" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-warehouse" style="color: #739c53;"></i></div>
            <div class="card-content">
                <div class="card-title-text">Filial 103</div>
                <div class="card-desc">Acesso direto ao diretório de arquivos e relatórios da filial 103.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

with col_o2:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://tecadi-my.sharepoint.com/:f:/g/personal/luis_avila_tecadi_com_br/IgBgRYu5oFERTK3Mu9LqghnTAY1yeIAKqWmCjVYIGhS7LNU?e=IR9cDX" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-warehouse" style="color: #053363;"></i></div>
            <div class="card-content">
                <div class="card-title-text">Filial 107</div>
                <div class="card-desc">Acesso direto ao diretório de arquivos e relatórios da filial 107.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

with col_o3:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://tecadi-my.sharepoint.com/:f:/g/personal/luis_avila_tecadi_com_br/IgB3CNrwgvSHTprjT1DC2LhuAbsP6hPRD1rE17I2HeLjEuU?e=Eix6Di" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-warehouse" style="color: #660707;"></i></div>
            <div class="card-content">
                <div class="card-title-text">Filial 108</div>
                <div class="card-desc">Acesso direto ao diretório de arquivos e relatórios da filial 108.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)

with col_o4:
    st.markdown("""
        <div class="netflix-card">
            <a href="https://tecadi-my.sharepoint.com/:f:/g/personal/luis_avila_tecadi_com_br/IgCKuNQ9p9GpSKJLXzU6x8_XAbJId2-qWGntaZU6tY-py2w?e=08Kce3" target="_blank" class="full-card-link"></a>
            <div class="card-banner"><i class="fa-solid fa-warehouse" style="color: #914F13;"></i></div>
            <div class="card-content">
                <div class="card-title-text">Filial 117</div>
                <div class="card-desc">Acesso direto ao diretório de arquivos e relatórios da filial 117.</div>
            </div>
        </div>
    """, unsafe_allow_html=True)


# 5. Rodapé
st.markdown("""
    <div class="footer">
        <b>SETOR DE ACURACIDADE - TECADI LOGÍSTICA</b><br>
        Monitoramento de performance interna e integridade de estoque.
    </div>
""", unsafe_allow_html=True)
