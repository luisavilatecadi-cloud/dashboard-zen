"""Central de Inventário Geral - TECADI.

Upload da planilha de contagens -> andamento, comparador, listas de contagem e divergências.
Nada é gravado: os dados existem apenas durante a sessão.
"""
import re
from html import escape
from io import BytesIO

import pandas as pd
import streamlit as st
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter

# ----------------------------------------------------------------------------
# CONFIGURAÇÃO
# ----------------------------------------------------------------------------
st.set_page_config(page_title="Central de Inventário | TECADI", page_icon="📦", layout="wide")

AZUL_ESCURO, AZUL, AZUL_CLARO = "#133A68", "#1D569B", "#009FE3"
CINZA, AMARELO, LARANJA, VERMELHO = "#C9D3DE", "#F0B23E", "#C96A00", "#B3261E"

COLUNAS_OBRIGATORIAS = [
    "FILIAL", "INVENTARIO", "CODIGO_CLIENTE", "LOJA_CLIENTE", "ARMAZEM", "PRODUTO", "ENDERECO",
    "QUANTIDADE_ESPERADA", "CONTAGEM_001", "CONTAGEM_ATUAL", "STATUS_ENDERECO",
]
CHAVE = ["FILIAL", "INVENTARIO", "CODIGO_CLIENTE", "LOJA_CLIENTE", "ARMAZEM", "ENDERECO"]
STATUS_CONHECIDOS = {"FI", "DF", "AG"}
SEM_SKU = "(sem SKU)"

# Situações do comparador
S_NAO_CONTADO = "Não contado"
S_OK_1A = "Bateu na 1ª contagem"
S_RECONTAR = "1 contagem, diverge do saldo"
S_OK_REC = "Recontagem bateu com saldo"
S_DIV_CONF = "2 contagens iguais, diverge do saldo"
S_DIFERENTE = "Tudo diferente"
SITUACOES = [S_NAO_CONTADO, S_OK_1A, S_RECONTAR, S_OK_REC, S_DIV_CONF, S_DIFERENTE]

# Etapas do endereço
E_AJUSTADO = "Ajustado"        # contagem confere com o saldo: não precisa de análise nem recontagem
E_AJUSTAR = "A ajustar"        # contagem encerrada, mas ainda diverge do saldo

# Locais
FLOW_RACK, PICKING, PULMAO, SEM_LOCAL = "Flow rack", "Picking", "Pulmão", "Não identificado"
LOCAIS = [PICKING, PULMAO, FLOW_RACK, SEM_LOCAL]

st.markdown(
    f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700&display=swap');
html, body, .stApp, .stApp p, .stApp label, .stApp input, .stApp button, .stApp h1, .stApp h2,
.stApp h3, .stApp h4, .topo, .kpis, .linha, .leg {{ font-family: 'Inter', sans-serif; }}
header[data-testid="stHeader"], footer, #MainMenu, [data-testid="stToolbar"],
[data-testid="stDecoration"] {{ display: none !important; }}
.block-container {{ padding-top: 1.4rem; padding-bottom: 2rem; }}
.topo {{ background: {AZUL_ESCURO}; border-bottom: 4px solid {AZUL_CLARO}; border-radius: 8px;
         padding: 16px 22px; margin-bottom: 14px; }}
.topo b {{ color: #fff; font-size: 1.35rem; font-weight: 700; }}
.topo span {{ color: #D5E4F2; font-size: .9rem; display: block; }}
.kpis {{ display: grid; grid-template-columns: repeat(auto-fit, minmax(165px, 1fr)); gap: 10px;
         margin: 6px 0 18px; }}
.kpi {{ border: 1px solid #DCE5EE; border-radius: 8px; padding: 12px 14px; background: #fff; }}
.kpi .r {{ font-size: .8rem; color: #51657B; }}
.kpi .v {{ font-size: 1.65rem; font-weight: 700; color: {AZUL_ESCURO}; line-height: 1.25; }}
.kpi .d {{ font-size: .78rem; color: #51657B; }}
.linha {{ margin: 0 0 14px; }}
.linha .t {{ display: flex; justify-content: space-between; flex-wrap: wrap; gap: 4px 12px;
             font-size: .9rem; color: {AZUL_ESCURO}; margin-bottom: 5px; }}
.barra {{ display: flex; gap: 2px; height: 14px; }}
.kpi .barra {{ height: 8px; margin: 7px 0 6px; }}
.barra i {{ display: block; height: 100%; min-width: 3px; border-radius: 3px; }}
.leg {{ font-size: .8rem; color: #51657B; margin: 0 0 12px; }}
.leg i {{ display: inline-block; width: 10px; height: 10px; border-radius: 2px; margin: 0 5px 0 0; }}
.leg span {{ margin-right: 16px; }}
</style>
""",
    unsafe_allow_html=True,
)


# ----------------------------------------------------------------------------
# LEITURA E REGRAS DE NEGÓCIO
# ----------------------------------------------------------------------------
def para_numero(valor):
    """Converte texto em número. Vazio -> None; inválido -> ValueError."""
    if valor is None or pd.isna(valor) or not str(valor).strip():
        return None
    texto = str(valor).strip()
    if "," in texto:
        texto = texto.replace(".", "").replace(",", ".")
    numero = float(texto)
    return int(numero) if numero.is_integer() else numero


def iguais(a, b):
    """Compara duas leituras {SKU: quantidade}.

    Se alguma tiver quantidade sem SKU, compara pelo total do endereço; senão, SKU a SKU.
    """
    if SEM_SKU in a or SEM_SKU in b:
        return sum(a.values()) == sum(b.values())
    return {k: v for k, v in a.items() if v} == {k: v for k, v in b.items() if v}


def identificar_local(endereco):
    """Flow rack: 14 caracteres terminando em letra.
    Demais: rua = 3 primeiros caracteres; nível = 6º e 7º.
    Picking: níveis 1 e 2 até a rua 08A; somente nível 1 a partir da 08B. O restante é pulmão.
    """
    endereco = endereco.upper()
    if len(endereco) == 14 and endereco[-1].isalpha():
        return FLOW_RACK
    m = re.match(r"(\d{2})([A-Z])\d{2}(\d{2})", endereco)
    if len(endereco) == 14 or not m or int(m.group(3)) == 0:
        return SEM_LOCAL
    rua, nivel = (int(m.group(1)), m.group(2)), int(m.group(3))
    return PICKING if nivel <= (2 if rua <= (8, "A") else 1) else PULMAO


def classificar(saldo, leituras):
    """Classifica o endereço conforme saldo e contagens realizadas (em ordem)."""
    if not leituras:
        return S_NAO_CONTADO
    if iguais(leituras[-1], saldo):
        return S_OK_1A if len(leituras) == 1 else S_OK_REC
    if len(leituras) == 1:
        return S_RECONTAR
    for i in range(len(leituras)):
        for j in range(i + 1, len(leituras)):
            if iguais(leituras[i], leituras[j]):
                return S_DIV_CONF
    return S_DIFERENTE


@st.cache_data(show_spinner="Processando planilha...", max_entries=5)
def processar(conteudo):
    """Lê o Excel e devolve (linhas originais, endereços consolidados, saldo x contado por SKU, alertas, nº contagens)."""
    bruto = pd.read_excel(BytesIO(conteudo), dtype=str)
    bruto.columns = [str(c).strip().upper() for c in bruto.columns]
    faltando = [c for c in COLUNAS_OBRIGATORIAS if c not in bruto.columns]
    if faltando:
        raise ValueError("Colunas não encontradas: " + ", ".join(faltando))

    bruto = bruto.dropna(how="all").reset_index(drop=True)
    for c in bruto.columns:
        valores = [v.strip() if isinstance(v, str) and v.strip() else None for v in bruto[c]]
        bruto[c] = pd.Series(valores, index=bruto.index, dtype=object)

    cols_cont = {int(m.group(1)): c for c in bruto.columns if (m := re.fullmatch(r"CONTAGEM_(\d{3})", c))}
    alertas = []

    def alerta(tipo, endereco, detalhe):
        alertas.append({"Tipo": tipo, "Endereço": endereco or "-", "Detalhe": detalhe})

    grupos = {}
    for pos, reg in enumerate(bruto.to_dict("records"), start=2):
        endereco = reg["ENDERECO"]
        if not endereco:
            alerta("Linha sem endereço", None, f"Linha {pos} da planilha foi ignorada")
            continue

        def ler(coluna):
            try:
                return para_numero(reg[coluna])
            except ValueError:
                alerta("Quantidade inválida", endereco, f"{coluna} = '{reg[coluna]}' (linha {pos}) foi desconsiderada")
                return None

        chave = tuple(reg[c] or "" for c in CHAVE)
        g = grupos.setdefault(chave, {"saldo": {}, "tem_saldo": False, "cont": {}, "status": set(), "atual": 1})
        status = (reg["STATUS_ENDERECO"] or "").upper()
        g["status"].add(status)
        atual = ler("CONTAGEM_ATUAL")
        g["atual"] = max(g["atual"], int(atual or 1))

        esperado = ler("QUANTIDADE_ESPERADA")
        if esperado is not None:
            sku = reg["PRODUTO"] or SEM_SKU
            g["tem_saldo"] = True
            g["saldo"][sku] = g["saldo"].get(sku, 0) + esperado
        elif reg["PRODUTO"]:
            g["saldo"].setdefault(reg["PRODUTO"], 0)
        for n, coluna in cols_cont.items():
            qtd = ler(coluna)
            if qtd is not None:
                sku = reg["PRODUTO"] or SEM_SKU
                leitura = g["cont"].setdefault(n, {})
                leitura[sku] = leitura.get(sku, 0) + qtd

    enderecos, por_sku = [], []
    for chave, g in grupos.items():
        endereco, atual, cont, saldo = chave[-1], g["atual"], g["cont"], g["saldo"]

        # Status do endereço: na dúvida prevalece o menos avançado
        desconhecidos = g["status"] - STATUS_CONHECIDOS
        if desconhecidos:
            nomes = ", ".join(sorted(s or "(vazio)" for s in desconhecidos))
            alerta("Status desconhecido", endereco, f"{nomes}: tratado como pendente")
            status = nomes
        else:
            status = "AG" if "AG" in g["status"] else "DF" if "DF" in g["status"] else "FI"
        if len(g["status"]) > 1:
            alerta("Status misturado", endereco, "Linhas do mesmo endereço com status diferentes")

        # Quantas contagens estão concluídas
        if status == "FI":
            feitas = atual
        elif status == "DF":
            feitas = atual
            if atual > 1 and atual not in cont:
                feitas = atual - 1
                alerta("DF sem quantidade", endereco, f"{atual}ª contagem considerada pendente")
        else:
            feitas = atual - 1
            if atual in cont:
                alerta("Quantidade em contagem aberta", endereco,
                       f"{atual}ª contagem tem quantidade, mas o status é {status}: tratada como pendente")

        leituras = [cont.get(n, {}) for n in range(1, feitas + 1)]
        for n in range(1, feitas + 1):
            if n not in cont:
                alerta("Contagem concluída sem quantidade", endereco,
                       f"{n}ª contagem considerada como zero: confirmar se o endereço está vazio")

        skus = [s for s in dict.fromkeys(list(saldo) + [s for l in leituras for s in l]) if s != SEM_SKU]
        tem_sem_sku = any(SEM_SKU in l for l in leituras)
        if tem_sem_sku and len(skus) > 1:
            alerta("Quantidade sem SKU em endereço multi-SKU", endereco, "Comparação feita pelo total do endereço")
        if leituras and SEM_SKU in leituras[-1] and status == "FI":
            alerta("Encerrado sem SKU definido", endereco, "A última contagem não tem SKU")

        encerrado = status == "FI"
        situacao = classificar(saldo, leituras)
        if not encerrado:
            etapa = f"Falta {feitas + 1}ª contagem"
            acao = f"Realizar {feitas + 1}ª contagem"
        elif iguais(leituras[-1], saldo):
            etapa, acao = E_AJUSTADO, "Nenhuma"
        else:
            etapa, acao = E_AJUSTAR, "Analisar e ajustar"
        local = identificar_local(endereco)
        if local == SEM_LOCAL:
            alerta("Local não identificado", endereco, "Endereço fora do padrão de picking, pulmão e flow rack")
        total_saldo = sum(saldo.values())
        ultima = sum(leituras[-1].values()) if leituras else None

        linha = dict(zip(CHAVE, chave))
        linha.update({
            "SKU": ", ".join(skus) or None,
            "SALDO": total_saldo if (g["tem_saldo"] or leituras) else None,
            "DELTA": ultima - total_saldo if leituras else None,
            "FEITAS": feitas,
            "PROXIMA": 0 if encerrado else feitas + 1,
            "RUA": endereco[:3], "LOCAL": local, "ETAPA": etapa, "SITUACAO": situacao, "ACAO": acao,
            "SKU_INDEFINIDO": tem_sem_sku,
            "OK_1A": bool(leituras) and iguais(leituras[0], saldo),
        })
        for n, l in enumerate(leituras, start=1):
            linha[f"C{n}"] = sum(l.values())
        enderecos.append(linha)

        # Visão por SKU: quantidade sem SKU é atribuída somente se houver um único SKU no endereço
        if leituras:
            contado = dict(leituras[-1])
            if SEM_SKU in contado and len(skus) == 1:
                contado[skus[0]] = contado.get(skus[0], 0) + contado.pop(SEM_SKU)
            for sku in dict.fromkeys(list(saldo) + list(contado)):
                por_sku.append({**dict(zip(CHAVE, chave)), "LOCAL": local, "SKU": sku, "ENCERRADO": encerrado,
                                "SALDO": saldo.get(sku, 0), "CONTADO": contado.get(sku, 0)})

    if not enderecos:
        raise ValueError("Nenhum endereço encontrado na planilha.")

    df_end = pd.DataFrame(enderecos).sort_values(CHAVE).reset_index(drop=True)
    n_cont = max(max(cols_cont), int(df_end["FEITAS"].max()), int(df_end["PROXIMA"].max()))
    for n in range(1, n_cont + 1):
        if f"C{n}" not in df_end:
            df_end[f"C{n}"] = None
        df_end[f"C{n}"] = pd.to_numeric(df_end[f"C{n}"])
    for c in ("SALDO", "DELTA"):
        df_end[c] = pd.to_numeric(df_end[c])
    df_sku = pd.DataFrame(por_sku, columns=CHAVE + ["LOCAL", "SKU", "ENCERRADO", "SALDO", "CONTADO"])
    return bruto, df_end, df_sku, pd.DataFrame(alertas, columns=["Tipo", "Endereço", "Detalhe"]), n_cont


# ----------------------------------------------------------------------------
# APOIO VISUAL E EXPORTAÇÃO
# ----------------------------------------------------------------------------
def inteiro(n):
    return f"{n:,.0f}".replace(",", ".")


def pct(parte, total):
    return f"{parte / total * 100:.1f}%".replace(".", ",") if total else "-"


def barra(titulo, resumo, partes):
    """Barra empilhada: partes = [(valor, cor, rótulo)]."""
    segmentos = "".join(
        f'<i style="flex:{v} 1 0;background:{cor}" title="{escape(rot)}: {inteiro(v)}"></i>'
        for v, cor, rot in partes if v
    )
    return (f'<div class="linha"><div class="t"><b>{escape(titulo)}</b><span>{escape(resumo)}</span></div>'
            f'<div class="barra">{segmentos}</div></div>')


def legenda(itens):
    return '<div class="leg">' + "".join(
        f'<span><i style="background:{cor}"></i>{escape(rot)}</span>' for cor, rot in itens) + "</div>"


def gerar_excel(df, aba):
    saida = BytesIO()
    with pd.ExcelWriter(saida, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=aba)
        ws = writer.sheets[aba]
        for i, coluna in enumerate(df.columns, start=1):
            celula = ws.cell(1, i)
            celula.font = Font(bold=True, color="FFFFFF")
            celula.fill = PatternFill("solid", fgColor=AZUL_ESCURO.lstrip("#"))
            maior = max([len(str(coluna))] + [len(str(v)) for v in df[coluna].head(500) if pd.notna(v)])
            ws.column_dimensions[get_column_letter(i)].width = min(maior + 3, 45)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = ws.dimensions
        ws.page_setup.orientation = "landscape"
        ws.page_setup.fitToWidth, ws.page_setup.fitToHeight = 1, 0
        ws.sheet_properties.pageSetUpPr.fitToPage = True
        ws.print_title_rows = "1:1"
    return saida.getvalue()


def botao_excel(df, aba, arquivo, chave):
    st.download_button("⬇️ Baixar Excel", gerar_excel(df, aba), file_name=arquivo, key=chave, disabled=df.empty,
                       mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")


# ----------------------------------------------------------------------------
# TELA
# ----------------------------------------------------------------------------
st.markdown('<div class="topo"><b>Central de Inventário Geral</b>'
            "<span>Andamento, comparação de contagens e divergências</span></div>", unsafe_allow_html=True)

arquivo = st.file_uploader("Planilha de contagens (.xlsx)", type=["xlsx"])
if arquivo is None:
    st.info("Envie a planilha de contagens para começar.")
    st.stop()

try:
    bruto, base, base_sku, alertas, n_cont = processar(arquivo.getvalue())
except Exception as erro:
    st.error(f"Não foi possível ler a planilha. {erro}")
    st.stop()

# Filtros gerais (só aparecem os que têm mais de um valor)
opcoes = {"FILIAL": "Filial", "INVENTARIO": "Inventário", "CODIGO_CLIENTE": "Cliente", "ARMAZEM": "Armazém"}
ativos = [c for c in opcoes if base[c].nunique() > 1]
fixos = [f"{r} {base[c].iloc[0]}" for c, r in opcoes.items() if c not in ativos]
if fixos:
    st.caption("  |  ".join(fixos))

df, sku_df = base.copy(), base_sku.copy()
if ativos:
    for area, c in zip(st.columns(len(ativos)), ativos):
        escolha = area.multiselect(opcoes[c], sorted(base[c].unique()), placeholder="Todos")
        if escolha:
            df = df[df[c].isin(escolha)]
            sku_df = sku_df[sku_df[c].isin(escolha)]
if df.empty:
    st.warning("Nenhum endereço para os filtros selecionados.")
    st.stop()

qtd_local = df["LOCAL"].value_counts()
local = st.pills("Local", [x for x in LOCAIS if x != SEM_LOCAL or qtd_local.get(x, 0)], key="local",
                 format_func=lambda x: f"{x} ({inteiro(qtd_local.get(x, 0))})",
                 help="Sem seleção, mostra todos os locais")
if local:
    df = df[df["LOCAL"] == local]
    sku_df = sku_df[sku_df["LOCAL"] == local]
if df.empty:
    st.warning("Nenhum endereço neste local.")
    st.stop()

total = len(df)
ajustados = int((df["ETAPA"] == E_AJUSTADO).sum())
a_ajustar = int((df["ETAPA"] == E_AJUSTAR).sum())


def cartao(rotulo, valor, detalhe, partes=()):
    faixa = "".join(f'<i style="flex:{v} 1 0;background:{cor}"></i>' for v, cor in partes if v)
    return (f'<div class="kpi"><div class="r">{rotulo}</div><div class="v">{valor}</div>'
            f'<div class="barra">{faixa}</div><div class="d">{detalhe}</div></div>')


# Um único bloco: total, uma contagem por cartão e o resultado
cartoes = [cartao("Endereços", inteiro(total), "no inventário")]
resumo = []
for n in range(1, n_cont + 1):
    feitos = int((df["FEITAS"] >= n).sum())
    faltam = int((df["PROXIMA"] == n).sum())
    base_n = feitos + faltam
    cartoes.append(
        cartao(f"{n}ª contagem", pct(feitos, base_n), f"{inteiro(feitos)} feitos · {inteiro(faltam)} faltam",
               [(feitos, AZUL), (faltam, CINZA)])
        if base_n else cartao(f"{n}ª contagem", "-", "nenhum endereço"))
    resumo.append({"Contagem": f"{n}ª", "Endereços": base_n, "Feitos": feitos, "Faltam": faltam,
                   "% feito": round(feitos / base_n * 100, 1) if base_n else None})
cartoes.append(cartao("Ajustados", pct(ajustados, total), f"{inteiro(ajustados)} de {inteiro(total)}",
                      [(ajustados, AZUL), (total - ajustados, CINZA)]))
cartoes.append(cartao("A ajustar", inteiro(a_ajustar), "divergentes sem ajuste"))
st.markdown('<div class="kpis">' + "".join(cartoes) + "</div>", unsafe_allow_html=True)

aba_and, aba_comp, aba_lista, aba_sku, aba_alerta = st.tabs(
    ["Andamento", "Comparador", "Lista de contagem", "Divergência por SKU", f"Alertas ({len(alertas)})"])

NOMES_CONT = {f"C{n}": f"{n}ª contagem" for n in range(1, n_cont + 1)}

# --- ANDAMENTO --------------------------------------------------------------
with aba_and:
    visao = st.segmented_control("Ver por", ["Rua", "Local"], default="Rua", key="visao") or "Rua"
    grupo_col = "RUA" if visao == "Rua" else "LOCAL"

    cores = {1: CINZA, 2: AMARELO}
    etapas = [(E_AJUSTADO, "Ajustados", AZUL), (E_AJUSTAR, "A ajustar", VERMELHO)]
    etapas += [(f"Falta {n}ª contagem", f"Falta {n}ª", cores.get(n, LARANJA)) for n in range(1, n_cont + 1)]
    st.markdown(legenda([(cor, nome) for _, nome, cor in etapas]), unsafe_allow_html=True)

    quadro = pd.crosstab(df[grupo_col], df["ETAPA"]).reindex(columns=[e for e, _, _ in etapas], fill_value=0)
    html = ""
    for nome_grupo, linha in quadro.iterrows():
        soma = int(linha.sum())
        textos = [f"{nome} {inteiro(linha[e])}" for e, nome, _ in etapas if linha[e]]
        html += barra(f"{nome_grupo} ({inteiro(soma)})",
                      " · ".join(textos) + f" · {pct(linha[E_AJUSTADO], soma)} ajustado",
                      [(int(linha[e]), cor, nome) for e, nome, cor in etapas])
    st.markdown(html, unsafe_allow_html=True)

    with st.expander("Ver números em tabela"):
        tab_grupo = quadro.rename(columns={e: nome for e, nome, _ in etapas})
        tab_grupo.insert(0, "Endereços", quadro.sum(axis=1))
        tab_grupo["% ajustado"] = (quadro[E_AJUSTADO] / quadro.sum(axis=1) * 100).round(1)
        st.dataframe(tab_grupo.rename_axis(visao).reset_index(), hide_index=True, width="stretch")
        st.dataframe(pd.DataFrame(resumo), hide_index=True, width="stretch", placeholder="")
        contados_1a, ok_1a = int((df["FEITAS"] >= 1).sum()), int(df["OK_1A"].sum())
        st.caption(f"Assertividade da 1ª contagem: {pct(ok_1a, contados_1a)} "
                   f"({inteiro(ok_1a)} de {inteiro(contados_1a)} contados bateram com o saldo). "
                   "Da 2ª contagem em diante, a base é só o que precisou de recontagem.")

# --- COMPARADOR -------------------------------------------------------------
PREFIXO = "filtro_"


def limpar_filtros():
    for k in list(st.session_state):
        if k == "situacoes" or k.startswith(PREFIXO):
            del st.session_state[k]


def filtrar_coluna(dados, coluna, area):
    """Desenha o filtro da coluna conforme o tipo e devolve os dados filtrados."""
    serie = dados[coluna]
    if coluna in ("Endereço", "SKU"):
        texto = area.text_input(coluna, key=PREFIXO + coluna, placeholder="Um ou vários",
                                help="Aceita parte do código e lista colada do Excel")
        termos = [t for t in re.split(r"[\s,;]+", texto or "") if t]
        if not termos:
            return None
        return serie.fillna("").str.contains("|".join(map(re.escape, termos)), case=False)
    if pd.api.types.is_numeric_dtype(serie):
        a, b = area.columns(2)
        de = a.number_input(f"{coluna}: de", value=None, step=1.0, format="%g", key=f"{PREFIXO}{coluna}_de")
        ate = b.number_input("até", value=None, step=1.0, format="%g", key=f"{PREFIXO}{coluna}_ate")
        if de is None and ate is None:
            return None
        return serie.notna() & (serie >= (de if de is not None else float("-inf"))) & (
            serie <= (ate if ate is not None else float("inf")))
    escolha = area.multiselect(coluna, sorted(serie.dropna().unique()), key=PREFIXO + coluna, placeholder="Todos")
    return serie.isin(escolha) if escolha else None


with aba_comp:
    identificacao = {c: opcoes[c] for c in ativos}
    tabela = df[[*identificacao, "LOCAL", "RUA", "ENDERECO", "SKU", "SALDO", *NOMES_CONT, "DELTA", "SITUACAO",
                 "ETAPA", "ACAO", "SKU_INDEFINIDO"]].rename(columns={
                     **identificacao, **NOMES_CONT, "LOCAL": "Local", "RUA": "Rua", "ENDERECO": "Endereço",
                     "SALDO": "Saldo", "DELTA": "Diferença", "SITUACAO": "Situação", "ETAPA": "Etapa",
                     "ACAO": "Próxima ação", "SKU_INDEFINIDO": "Contagem sem SKU"})
    tabela["Contagem sem SKU"] = tabela["Contagem sem SKU"].map({True: "Sim", False: "Não"})

    qtd = df["SITUACAO"].value_counts()
    situacoes = st.pills("Situação (selecione uma ou mais)", SITUACOES, selection_mode="multi",
                         format_func=lambda x: f"{x} ({inteiro(qtd.get(x, 0))})", key="situacoes")
    c1, c2 = st.columns([6, 1], vertical_alignment="bottom")
    filtraveis = [c for c in tabela.columns if c != "Situação"]
    escolhidas = c1.multiselect("Colunas para filtrar", filtraveis, key=PREFIXO + "colunas",
                                default=["Rua", "Endereço", "SKU", "Etapa", "Diferença"])
    c2.button("Limpar filtros", on_click=limpar_filtros, width="stretch")

    mascara_tab = pd.Series(True, index=tabela.index)
    if situacoes:
        mascara_tab &= tabela["Situação"].isin(situacoes)
    for i in range(0, len(escolhidas), 5):
        for area, coluna in zip(st.columns(5), escolhidas[i:i + 5]):
            condicao = filtrar_coluna(tabela, coluna, area)
            if condicao is not None:
                mascara_tab &= condicao
    vis = df[mascara_tab]
    tabela = tabela[mascara_tab].reset_index(drop=True)

    st.caption(f"{inteiro(len(tabela))} de {inteiro(total)} endereços. Diferença = última contagem − saldo. "
               "Selecione uma linha para ver o detalhe.")
    evento = st.dataframe(tabela, hide_index=True, width="stretch", height=430, on_select="rerun", placeholder="",
                          selection_mode="single-row",
                          column_config={"Diferença": st.column_config.NumberColumn(format="%+g")})
    botao_excel(tabela, "Comparador", "comparador_contagens.xlsx", "xls_comp")

    selecionada = [i for i in evento.selection.rows if i < len(vis)]
    if selecionada:
        alvo = vis.iloc[selecionada[0]]
        mascara = pd.Series(True, index=bruto.index)
        for c in CHAVE:
            mascara &= bruto[c].fillna("") == alvo[c]
        st.markdown(f"**Linhas originais do endereço {alvo['ENDERECO']}**")
        st.dataframe(bruto[mascara].drop(columns=[c for c in CHAVE if c != "ENDERECO"]), hide_index=True,
                     width="stretch", placeholder="")

# --- LISTA DE CONTAGEM ------------------------------------------------------
with aba_lista:
    l1, l2, l3 = st.columns([3, 2, 2])
    tipo = l1.radio("Listar", ["Recontagens", "Falta 1ª contagem", "Todos"], horizontal=True)
    ruas_lista = l2.multiselect("Rua", sorted(df["RUA"].unique()), placeholder="Todas", key="ruas_lista")
    cega = l3.toggle("Lista cega", value=True, help="Oculta SKU, saldo e contagens anteriores do conferente")

    lista = df[df["PROXIMA"] > 0]
    if tipo == "Recontagens":
        lista = lista[lista["FEITAS"] > 0]
    elif tipo == "Falta 1ª contagem":
        lista = lista[lista["FEITAS"] == 0]
    if ruas_lista:
        lista = lista[lista["RUA"].isin(ruas_lista)]
    lista = lista.sort_values(["FILIAL", "INVENTARIO", "ARMAZEM", "ENDERECO"])

    saida = pd.DataFrame({
        "Filial": lista["FILIAL"], "Inventário": lista["INVENTARIO"], "Armazém": lista["ARMAZEM"],
        "Local": lista["LOCAL"], "Rua": lista["RUA"], "Endereço": lista["ENDERECO"],
        "Contagem": lista["PROXIMA"].map(lambda n: f"{n}ª"),
    })
    if cega:
        for c in ("SKU contado", "Quantidade", "Conferente"):
            saida[c] = ""
    else:
        saida["SKU"], saida["Saldo"] = lista["SKU"], lista["SALDO"]
        for c, nome in NOMES_CONT.items():
            if lista[c].notna().any():
                saida[nome] = lista[c]
        saida["Diferença"] = lista["DELTA"]
    st.caption(f"{inteiro(len(saida))} endereços, em ordem de endereço.")
    st.dataframe(saida, hide_index=True, width="stretch")
    botao_excel(saida, "Contagem", "lista_contagem.xlsx", "xls_lista")

# --- DIVERGÊNCIA POR SKU ----------------------------------------------------
with aba_sku:
    previa = st.toggle("Incluir endereços que ainda aguardam recontagem (prévia)", value=False)
    dsku = sku_df if previa else sku_df[sku_df["ENCERRADO"].astype(bool)]
    dsku = dsku.assign(DIF=dsku["CONTADO"] - dsku["SALDO"])
    dsku = dsku[dsku["DIF"] != 0]
    if dsku.empty:
        st.success("Nenhuma divergência nos endereços considerados.")
    else:
        dsku = dsku.assign(SOBRA=dsku["DIF"].clip(lower=0), FALTA=-dsku["DIF"].clip(upper=0))
        m1, m2, m3 = st.columns(3)
        m1.metric("Sobra (un.)", inteiro(dsku["SOBRA"].sum()))
        m2.metric("Falta (un.)", inteiro(dsku["FALTA"].sum()))
        m3.metric("Resultado líquido (un.)", inteiro(dsku["DIF"].sum()))
        grupo = [*ativos, "SKU"]
        resumo_sku = dsku.groupby(grupo).agg(
            enderecos=("ENDERECO", "nunique"), saldo=("SALDO", "sum"), contado=("CONTADO", "sum"),
            sobra=("SOBRA", "sum"), falta=("FALTA", "sum"), liquido=("DIF", "sum"),
            lista=("ENDERECO", lambda s: ", ".join(sorted(set(s))))).reset_index()
        resumo_sku = resumo_sku.sort_values("liquido", key=abs, ascending=False).rename(columns={
            **identificacao, "enderecos": "Endereços divergentes", "saldo": "Saldo", "contado": "Contado",
            "sobra": "Sobra", "falta": "Falta", "liquido": "Líquido", "lista": "Onde"})
        st.caption("Saldo e contado consideram só os endereços divergentes. "
                   "Sobra e falta do mesmo SKU podem indicar troca de endereço.")
        st.dataframe(resumo_sku, hide_index=True, width="stretch")
        botao_excel(resumo_sku, "Divergencia SKU", "divergencia_sku.xlsx", "xls_sku")

# --- ALERTAS ----------------------------------------------------------------
with aba_alerta:
    st.caption("Inconsistências da planilha inteira, sem aplicar os filtros.")
    if alertas.empty:
        st.success("Nenhuma inconsistência encontrada na planilha.")
    else:
        st.dataframe(alertas, hide_index=True, width="stretch")
        botao_excel(alertas, "Alertas", "alertas_inventario.xlsx", "xls_alerta")
