from pathlib import Path
import json
import pandas as pd
import streamlit as st
import altair as alt

# ==================================================
# CONFIGURAÇÕES
# ==================================================

ROOT = Path(__file__).resolve().parent
GOLD = ROOT / "data" / "gold"

st.set_page_config(
    page_title="SRAG | Observatório de Dados",
    page_icon="📊",
    layout="wide"
)

# ==================================================
# IDENTIDADE VISUAL
# ==================================================

st.markdown("""
<style>

.block-container {
    padding-top: 2rem;
    max-width: 1500px;
}

[data-testid="stMetricValue"] {
    font-size: clamp(1.2rem, 2.1vw, 2.2rem);
}

[data-testid="stMetricLabel"] {
    font-weight: 600;
}

[data-testid="stSidebar"] {
    background: #edf3f6;
}

[data-testid="stSidebar"] * {
    color: #17364a;
}

.hero {
    background: linear-gradient(115deg, #102d40, #17677a);
    color: white;
    padding: 30px;
    border-radius: 20px;
    margin-bottom: 20px;
}

.hero h1 {
    color: white;
    margin: 0;
    font-size: 2.1rem;
    padding: 8px 0;
}

.hero p {
    color: #d5e9ef;
    margin: 8px 0 0;
}

.eyebrow {
    font-size: .75rem;
    letter-spacing: 2px;
    font-weight: 700;
    color: #a5e0dc;
}

[data-testid="stMetric"] {
    border-radius: 15px;
    padding: 16px;
    border-top: 3px solid #168b92;
}

[data-testid="stTabs"] button {
    font-weight: 600;
}

</style>
""", unsafe_allow_html=True)

# ==================================================
# METADADOS E VALIDAÇÃO
# ==================================================

meta = GOLD / "metadados_gold.json"

if not meta.exists():
    st.error("Execute os notebooks Silver e Gold.")
    st.stop()

try:
    m = json.loads(meta.read_text(encoding="utf-8"))

except (OSError, ValueError):
    st.error(
        "Metadados Gold ilegíveis. "
        "Execute novamente o notebook Gold."
    )
    st.stop()

FILES = [
    "registros_por_ano.csv",
    "registros_por_mes.csv",
    "registros_por_uf.csv",
    "registros_por_sexo.csv",
    "registros_por_faixa_etaria.csv",
    "registros_por_raca.csv",
    "internacoes_uti.csv",
    "obitos_por_ano.csv",
    "desfechos.csv",
    "sintomas_frequencia.csv",
    "preenchimento_variaveis.csv"
]

if not m.get("completo") or any(
    not (GOLD / f).exists()
    or f not in m.get("arquivos", {})
    for f in FILES
):
    st.error(
        "Execute a versão ampliada dos notebooks "
        "Silver e Gold."
    )
    st.stop()

# ==================================================
# CARREGAMENTO DOS DADOS
# ==================================================

@st.cache_data
def ler(nome, versao):

    return pd.read_csv(
        GOLD / nome,
        keep_default_na=False,
        dtype={"mes": str}
        if nome == "registros_por_mes.csv"
        else None
    )


def carregar(nome):

    return ler(nome, m["gerado_em"])


base = carregar(FILES[0])

if base.empty:
    st.warning("A Gold não contém registros.")
    st.stop()

lo = int(base.ano.min())
hi = int(base.ano.max())

# ==================================================
# PALETA E RÓTULOS
# ==================================================

PALETA = [
    "#17677a",
    "#38a5a0",
    "#d9a441",
    "#698ab4",
    "#a67bb5",
    "#d47e70",
    "#a8b6be",
    "#61717c"
]

MESES = {
    str(i): v
    for i, v in enumerate([
        "Jan", "Fev", "Mar", "Abr",
        "Mai", "Jun", "Jul", "Ago",
        "Set", "Out", "Nov", "Dez"
    ], 1)
}

FAIXAS = [
    "0–4",
    "5–11",
    "12–17",
    "18–29",
    "30–44",
    "45–59",
    "60–79",
    "80+",
    "Não informado"
]

ROTULOS = {
    "uf": "UF de notificação",
    "sexo": "Sexo",
    "faixa_etaria": "Faixa etária",
    "raca": "Raça/cor",
    "uti": "Internação em UTI",
    "desfecho": "Desfecho clínico",
    "data_notificacao": "Data de notificação",
    "FEBRE": "Febre",
    "TOSSE": "Tosse",
    "GARGANTA": "Dor de garganta",
    "DISPNEIA": "Dispneia",
    "DESC_RESP": "Desconforto respiratório",
    "SATURACAO": "Saturação baixa",
    "DIARREIA": "Diarreia",
    "VOMITO": "Vômito"
}

COLUNAS = {
    "ano": "Ano da base",
    "mes": "Mês",
    "sintoma": "Sintoma",
    "quantidade_registros": "Registros",
    "quantidade_obitos": "Óbitos por SRAG",
    "variavel": "Variável",
    "validos": "Valores válidos",
    "total_registros": "Total de registros",
    "nao_validos": "Valores não válidos",
    "percentual_preenchimento": "Preenchimento válido (%)",
    "percentual": "Percentual (%)",
    **ROTULOS
}

# ==================================================
# BARRA LATERAL
# ==================================================

st.sidebar.title("Explorar dados")

st.sidebar.caption(
    "Selecione um ou mais valores. "
    "Todos os gráficos acompanham os filtros."
)


def limpar():

    for k in [
        "periodo",
        "uf",
        "sexo",
        "faixa_etaria"
    ]:
        st.session_state.pop(k, None)


st.sidebar.button(
    "↺ Limpar filtros",
    on_click=limpar,
    use_container_width=True
)

periodo = (
    st.sidebar.slider(
        "Ano da base",
        lo,
        hi,
        (lo, hi),
        key="periodo"
    )
    if lo < hi else (lo, hi)
)

filtros = {}

for c, label in [
    ("uf", "UF de notificação"),
    ("sexo", "Sexo"),
    ("faixa_etaria", "Faixa etária")
]:

    opcoes = sorted(
        base[c].unique().tolist()
    )

    if c == "faixa_etaria":

        opcoes = [
            x for x in FAIXAS
            if x in opcoes
        ] + [
            x for x in opcoes
            if x not in FAIXAS
        ]

    filtros[c] = st.sidebar.multiselect(
        label,
        opcoes,
        key=c,
        placeholder="Todas as categorias"
    )

st.sidebar.divider()

st.sidebar.caption(
    "Fonte: Portal de Dados Abertos do SUS. "
    "Os dados exibidos vêm exclusivamente "
    "da camada Gold."
)

# ==================================================
# FUNÇÕES AUXILIARES
# ==================================================

def filtrar(d):

    d = d[d.ano.between(*periodo)]

    for c, v in filtros.items():

        if v:
            d = d[d[c].isin(v)]

    return d


def dados(nome):

    return filtrar(carregar(nome))


def fmt(n):

    if pd.isna(n):
        return "—"

    return f"{int(n):,}".replace(",", ".")


def fmt_pct(n):

    if pd.isna(n):
        return "—"

    return f"{n:.2f}%".replace(".", ",")


EIXO_BR = alt.Axis(
    labelExpr="replace(format(datum.value, ',d'), /,/g, '.')"
)

# ==================================================
# CABEÇALHO CORRIGIDO
# ==================================================

st.markdown(
    '<div class="hero">'
    '<div class="eyebrow">'
    'OBSERVATÓRIO DE SAÚDE · ENGENHARIA DE DADOS'
    '</div>'
    '<h1>SRAG | Observatório de Dados</h1>'
    '<p>SIVEP-Gripe · Ministério da Saúde · 2019–2026</p>'
    '</div>',
    unsafe_allow_html=True
)

# ==================================================
# INDICADORES PRINCIPAIS
# ==================================================

b = filtrar(base)

u = dados("internacoes_uti.csv")

ob = dados("obitos_por_ano.csv")

qualidade = (
    dados("preenchimento_variaveis.csv")
    .groupby("variavel", as_index=False)[
        ["validos", "total_registros"]
    ]
    .sum()
)

if not qualidade.validos.between(
    0,
    qualidade.total_registros
).all():

    st.error(
        "Contagens de qualidade inconsistentes na Gold."
    )

    st.stop()


def tem_validos(campo):

    return qualidade.loc[
        qualidade.variavel.eq(campo),
        "validos"
    ].sum() > 0


total = b.quantidade_registros.sum()

ufs = """
AC AL AP AM BA CE DF ES GO MA MT MS MG
PA PB PR PE PI RJ RN RS RO RR SC SP SE TO
""".split()

total_uti = (
    u.loc[
        u.uti.eq("Sim"),
        "quantidade_registros"
    ].sum()
    if tem_validos("uti")
    else None
)

total_obitos = (
    ob.quantidade_obitos.sum()
    if tem_validos("desfecho")
    else None
)

total_ufs = b.loc[
    b.uf.isin(ufs),
    "uf"
].nunique()

indicadores = [
    ("Registros", total),
    ("Internações em UTI", total_uti),
    ("Óbitos por SRAG", total_obitos),
    ("UFs com registros", total_ufs)
]

cols = st.columns(4)

for col, (label, value) in zip(cols, indicadores):

    with col:

        st.metric(
            label,
            fmt(value) if value is not None else "—",
            border=True
        )

st.caption(
    "— indica ausência de valores válidos "
    "para calcular o indicador."
)

st.caption(
    f"Recorte: {periodo[0]}–{periodo[1]} "
    f"· {fmt(total)} registros. "
    "A base de 2026 é parcial. "
    "O ano da base não equivale necessariamente "
    "ao ano da notificação."
)

if not total:
    st.warning(
        "Nenhum registro corresponde aos filtros selecionados."
    )

# ==================================================
# TABELAS E EXPORTAÇÃO
# ==================================================

def tabela(d, nome):

    d = d.rename(columns=COLUNAS)

    with st.expander("Ver tabela e exportar"):

        st.dataframe(
            d,
            hide_index=True,
            use_container_width=True
        )

        st.download_button(
            "Baixar CSV",
            d.to_csv(index=False).encode("utf-8-sig"),
            file_name=nome + ".csv",
            mime="text/csv",
            key="dl_" + nome
        )

# ==================================================
# FUNÇÃO PRINCIPAL DOS GRÁFICOS
# ==================================================

def graf(
    nome,
    dim,
    titulo,
    sub="",
    tipo="horizontal",
    ordem=None,
    cor="#17677a"
):

    with st.container(border=True):

        st.subheader(titulo)

        if sub:
            st.caption(sub)

        d = (
            dados(nome)
            .groupby(dim, as_index=False)
            .quantidade_registros.sum()
        )

        if d.empty:

            st.info(
                "Nenhum registro ou ocorrência "
                "registrada neste recorte."
            )

            return

        if (
            dim == "mes"
            and not tem_validos("data_notificacao")
        ):

            st.warning(
                "Nenhuma data de notificação válida. "
                "Confira a Silver e a Gold."
            )

            tabela(d, dim)

            return

        d[dim] = d[dim].astype(str)

        if dim == "mes":

            d[dim] = d[dim].map(
                lambda x: MESES.get(x, x)
            )

        if dim == "sintoma":

            d[dim] = d[dim].map(
                lambda x: ROTULOS.get(x, x)
            )

        q = "quantidade_registros"

        categorias = d[dim].tolist()

        if ordem is not None:

            ordem = [str(x) for x in ordem]

            ordem = [
                x for x in ordem
                if x in categorias
            ] + [
                x for x in categorias
                if x not in ordem
            ]

        else:

            ordem = d.sort_values(
                q,
                ascending=False
            )[dim].tolist()

        d["valor_br"] = d[q].map(fmt)

        tip = [
            alt.Tooltip(
                f"{dim}:N",
                title=titulo
            ),
            alt.Tooltip(
                "valor_br:N",
                title="Registros"
            )
        ]

        ch = alt.Chart(d)

        # ==========================================
        # GRÁFICOS DE ROSCA
        # ==========================================

        if tipo == "donut":

            soma = d[q].sum()

            if soma <= 0:

                st.info(
                    "Sem registros para representar."
                )

                tabela(d, dim)

                return

            d["percentual"] = 100 * d[q] / soma

            d["percentual_br"] = (
                d["percentual"].map(fmt_pct)
            )

            if dim == "uti":

                dominio = [
                    "Sim",
                    "Não",
                    "Ignorado",
                    "Não informado",
                    "Inválido"
                ]

                cores = [
                    "#17677a",
                    "#38a5a0",
                    "#61717c",
                    "#d9a441",
                    "#d47e70"
                ]

            elif dim == "sexo":

                dominio = [
                    "Feminino",
                    "Masculino",
                    "Ignorado",
                    "Não informado",
                    "Inválido"
                ]

                cores = [
                    "#17677a",
                    "#d9a441",
                    "#61717c",
                    "#a8b6be",
                    "#d47e70"
                ]

            else:

                dominio = categorias
                cores = PALETA

            # Preservar categorias adicionais
            # eventualmente encontradas na Gold.

            extras = [
                x for x in categorias
                if x not in dominio
            ]

            dominio = dominio + extras

            cores = cores + [
                PALETA[i % len(PALETA)]
                for i in range(len(extras))
            ]

            mapa_cores = dict(zip(dominio, cores))

            dominio = [
                x for x in dominio
                if x in categorias
            ]

            cores = [
                mapa_cores[x]
                for x in dominio
            ]

            # Rosca centralizada, com dimensões
            # ajustadas para evitar cortes.

            rosca = alt.Chart(d).mark_arc(
                innerRadius=60,
                outerRadius=92,
                stroke="white",
                strokeWidth=2
            ).encode(

                theta=alt.Theta(
                    f"{q}:Q"
                ),

                color=alt.Color(
                    f"{dim}:N",

                    scale=alt.Scale(
                        domain=dominio,
                        range=cores
                    ),

                    legend=alt.Legend(
                        title=None,
                        orient="bottom",
                        columns=2,
                        labelLimit=230,
                        labelFontSize=12,
                        symbolSize=120
                    )
                ),

                tooltip=tip + [
                    alt.Tooltip(
                        "percentual_br:N",
                        title="Percentual"
                    )
                ]

            )

            centro = pd.DataFrame({
                "total": [fmt(soma)],
                "descricao": ["Registros"]
            })

            numero = alt.Chart(centro).mark_text(
                fontSize=19,
                fontWeight="bold",
                color="#17677a",
                dy=-8
            ).encode(
                text="total:N"
            )

            descricao = alt.Chart(centro).mark_text(
                fontSize=12,
                color="#71808a",
                dy=15
            ).encode(
                text="descricao:N"
            )

            # Padding corrigido.
            # Evita o erro:
            # Cannot create property 'bottom' on number '25'

            ch = (
                rosca + numero + descricao
            ).properties(
                height=340,
                padding={
                    "top": 25,
                    "bottom": 25,
                    "left": 15,
                    "right": 15
                }
            )

        # ==========================================
        # GRÁFICO DE LINHA
        # ==========================================

        elif tipo == "linha":

            ch = ch.mark_line(
                point=True,
                color=cor,
                strokeWidth=3
            ).encode(

                x=alt.X(
                    f"{dim}:O",
                    sort=ordem,
                    title=None,
                    axis=alt.Axis(
                        labelAngle=0,
                        labelOverlap=False
                    )
                ),

                y=alt.Y(
                    f"{q}:Q",
                    title="Registros",
                    axis=EIXO_BR,
                    scale=alt.Scale(zero=True)
                ),

                tooltip=tip

            ).properties(
                height=300
            )

        # ==========================================
        # GRÁFICOS DE BARRAS VERTICAIS
        # ==========================================

        elif tipo == "vertical":

            base_grafico = alt.Chart(d).encode(

                x=alt.X(
                    f"{dim}:O",
                    sort=ordem,
                    title=None,
                    axis=alt.Axis(
                        labelAngle=0,
                        labelOverlap=False,
                        labelFontSize=11
                    )
                ),

                y=alt.Y(
                    f"{q}:Q",
                    title="Registros",
                    axis=EIXO_BR,
                    scale=alt.Scale(
                        domain=[
                            0,
                            max(
                                1,
                                float(d[q].max()) * 1.20
                            )
                        ]
                    )
                )
            )

            barras = base_grafico.mark_bar(
                color=cor,
                cornerRadiusTopLeft=5,
                cornerRadiusTopRight=5
            ).encode(
                tooltip=tip
            )

            rotulos = base_grafico.mark_text(
                dy=-9,
                fontSize=11,
                color="#17364a"
            ).encode(
                text="valor_br:N"
            )

            ch = (
                barras + rotulos
            ).properties(
                height=310
            )

        # ==========================================
        # GRÁFICOS DE BARRAS HORIZONTAIS
        # ==========================================

        else:

            base_grafico = alt.Chart(d).encode(

                y=alt.Y(
                    f"{dim}:N",
                    sort=ordem,
                    title=None,
                    axis=alt.Axis(
                        labelLimit=300,
                        labelOverlap=False,
                        labelFontSize=12
                    )
                ),

                x=alt.X(
                    f"{q}:Q",
                    title="Registros",
                    axis=EIXO_BR,
                    scale=alt.Scale(
                        domain=[
                            0,
                            max(
                                1,
                                float(d[q].max()) * 1.27
                            )
                        ]
                    )
                )
            )

            barras = base_grafico.mark_bar(
                color=cor,
                cornerRadiusTopRight=5,
                cornerRadiusBottomRight=5
            ).encode(
                tooltip=tip
            )

            rotulos = base_grafico.mark_text(
                align="left",
                dx=6,
                fontSize=11,
                color="#17364a"
            ).encode(
                text="valor_br:N"
            )

            ch = (
                barras + rotulos
            ).properties(
                height=max(
                    260,
                    38 * len(d)
                )
            )

        # ==========================================
        # EXIBIÇÃO DOS GRÁFICOS
        # ==========================================

        st.altair_chart(
            ch,
            use_container_width=True
        )

        tabela(
            d.drop(
                columns=[
                    "valor_br",
                    "percentual_br"
                ],
                errors="ignore"
            ),
            dim
        )

# ==================================================
# ABAS DO DASHBOARD
# ==================================================

abas = st.tabs([
    "Visão geral",
    "Perfil demográfico",
    "Perfil clínico",
    "Qualidade dos dados"
])

# ==================================================
# ABA 1 — VISÃO GERAL
# ==================================================

with abas[0]:

    graf(
        "registros_por_ano.csv",
        "ano",
        "Evolução dos registros",
        "Contagem por ano do arquivo de origem.",
        tipo="vertical",
        ordem=range(lo, hi + 1)
    )

    graf(
        "registros_por_mes.csv",
        "mes",
        "Distribuição mensal",
        "Mês da notificação, considerando "
        "o recorte selecionado.",
        tipo="vertical",
        ordem=list(MESES.values()) + [
            "Não informado"
        ],
        cor="#38a5a0"
    )

    graf(
        "registros_por_uf.csv",
        "uf",
        "Distribuição geográfica",
        "UF de notificação, não de residência.",
        cor="#17677a"
    )

# ==================================================
# ABA 2 — PERFIL DEMOGRÁFICO
# ==================================================

with abas[1]:

    a, c = st.columns(2)

    with a:

        graf(
            "registros_por_sexo.csv",
            "sexo",
            "Sexo registrado",
            tipo="donut"
        )

    with c:

        graf(
            "registros_por_raca.csv",
            "raca",
            "Raça/cor registrada",
            cor="#698ab4"
        )

    graf(
        "registros_por_faixa_etaria.csv",
        "faixa_etaria",
        "Faixa etária",
        ordem=FAIXAS,
        cor="#17677a"
    )

# ==================================================
# ABA 3 — PERFIL CLÍNICO
# ==================================================

with abas[2]:

    a, c = st.columns(2)

    with a:

        graf(
            "internacoes_uti.csv",
            "uti",
            "Internação em UTI",
            tipo="donut"
        )

    with c:

        graf(
            "desfechos.csv",
            "desfecho",
            "Desfechos clínicos",
            cor="#698ab4"
        )

    # ==============================================
    # ÓBITOS POR ANO
    # ==============================================

    with st.container(border=True):

        st.subheader(
            "Óbitos por SRAG por ano da base"
        )

        if not tem_validos("desfecho"):

            st.info(
                "Sem desfechos válidos neste recorte."
            )

        else:

            mortes = (
                ob.groupby(
                    "ano",
                    as_index=False
                )
                .quantidade_obitos.sum()
            )

            anos_validos = (
                b.groupby(
                    "ano",
                    as_index=False
                )
                .quantidade_registros.sum()[["ano"]]
            )

            qano = dados(
                "preenchimento_variaveis.csv"
            )

            qano = (
                qano[qano.variavel.eq("desfecho")]
                .groupby("ano", as_index=False)
                .validos.sum()
            )

            mortes = (
                anos_validos
                .merge(
                    qano,
                    on="ano",
                    how="left"
                )
                .merge(
                    mortes,
                    on="ano",
                    how="left"
                )
            )

            mortes["quantidade_obitos"] = (
                mortes.quantidade_obitos
                .fillna(0)
                .where(
                    mortes.validos.gt(0)
                )
            )

            mortes["valor_br"] = (
                mortes.quantidade_obitos.map(fmt)
            )

            maximo = mortes.quantidade_obitos.max()

            if pd.isna(maximo):
                maximo = 1

            base_mortes = alt.Chart(mortes).encode(

                x=alt.X(
                    "ano:O",
                    title="Ano da base",
                    axis=alt.Axis(
                        labelAngle=0,
                        labelOverlap=False
                    )
                ),

                y=alt.Y(
                    "quantidade_obitos:Q",
                    title="Óbitos por SRAG",
                    axis=EIXO_BR,
                    scale=alt.Scale(
                        domain=[
                            0,
                            max(
                                1,
                                float(maximo) * 1.20
                            )
                        ]
                    )
                )
            )

            barras = base_mortes.mark_bar(
                color="#698ab4",
                cornerRadiusTopLeft=5,
                cornerRadiusTopRight=5
            ).encode(

                tooltip=[
                    alt.Tooltip(
                        "ano:O",
                        title="Ano da base"
                    ),
                    alt.Tooltip(
                        "valor_br:N",
                        title="Óbitos por SRAG"
                    )
                ]

            )

            rotulos = base_mortes.mark_text(
                dy=-9,
                fontSize=11
            ).encode(
                text="valor_br:N"
            )

            st.altair_chart(
                (barras + rotulos).properties(
                    height=310
                ),
                use_container_width=True
            )

            tabela(
                mortes[[
                    "ano",
                    "quantidade_obitos"
                ]],
                "obitos"
            )

    # ==============================================
    # SINTOMAS
    # ==============================================

    graf(
        "sintomas_frequencia.csv",
        "sintoma",
        "Sintomas registrados como presentes",
        "Um registro pode apresentar "
        "mais de um sintoma.",
        cor="#38a5a0"
    )

# ==================================================
# ABA 4 — QUALIDADE DOS DADOS
# ==================================================

with abas[3]:

    with st.container(border=True):

        st.subheader(
            "Completude e validade dos dados"
        )

        st.caption(
            "Percentual de valores válidos entre "
            "todos os registros do recorte. "
            "Exclui ausentes, ignorados e inválidos; "
            "não mede a exatidão clínica da informação."
        )

        q = qualidade.copy()

        if q.empty:

            st.info(
                "Nenhum registro no recorte."
            )

        else:

            q["nao_validos"] = (
                q.total_registros - q.validos
            )

            q["percentual_preenchimento"] = (
                100 * q.validos /
                q.total_registros.where(
                    q.total_registros.ne(0)
                )
            )

            q["variavel"] = q.variavel.map(
                lambda x: ROTULOS.get(x, x)
            )

            q = q.sort_values(
                "percentual_preenchimento",
                ascending=False
            )

            # ======================================
            # CLASSIFICAÇÃO VISUAL DA QUALIDADE
            # ======================================

            def faixa_qualidade(x):

                if pd.isna(x):
                    return "Sem denominador"

                if x >= 90:
                    return "90% ou mais"

                if x >= 70:
                    return "70% a menos de 90%"

                return "Abaixo de 70%"

            q["faixa"] = (
                q.percentual_preenchimento.map(
                    faixa_qualidade
                )
            )

            q["rotulo"] = (
                q.percentual_preenchimento.map(
                    fmt_pct
                )
            )

            q["validos_br"] = q.validos.map(fmt)

            q["nao_validos_br"] = (
                q.nao_validos.map(fmt)
            )

            q["total_br"] = (
                q.total_registros.map(fmt)
            )

            ordem = q.variavel.tolist()

            base_q = alt.Chart(q).encode(

                y=alt.Y(
                    "variavel:N",
                    sort=ordem,
                    title=None,
                    axis=alt.Axis(
                        labelLimit=300,
                        labelOverlap=False,
                        labelFontSize=12
                    )
                ),

                x=alt.X(
                    "percentual_preenchimento:Q",
                    title="Preenchimento válido (%)",
                    scale=alt.Scale(
                        domain=[0, 115]
                    ),
                    axis=alt.Axis(
                        values=list(
                            range(0, 101, 10)
                        )
                    )
                )
            )

            barras = base_q.mark_bar(
                cornerRadiusTopRight=4,
                cornerRadiusBottomRight=4
            ).encode(

                color=alt.Color(
                    "faixa:N",
                    title="Faixas de referência visual",

                    scale=alt.Scale(

                        domain=[
                            "90% ou mais",
                            "70% a menos de 90%",
                            "Abaixo de 70%",
                            "Sem denominador"
                        ],

                        range=[
                            "#168b92",
                            "#d9a441",
                            "#c65e5e",
                            "#a8b6be"
                        ]
                    ),

                    legend=alt.Legend(
                        orient="bottom",
                        columns=2,
                        labelLimit=250
                    )
                ),

                tooltip=[

                    alt.Tooltip(
                        "variavel:N",
                        title="Variável"
                    ),

                    alt.Tooltip(
                        "rotulo:N",
                        title="Preenchimento válido"
                    ),

                    alt.Tooltip(
                        "validos_br:N",
                        title="Valores válidos"
                    ),

                    alt.Tooltip(
                        "nao_validos_br:N",
                        title="Valores não válidos"
                    ),

                    alt.Tooltip(
                        "total_br:N",
                        title="Total de registros"
                    )
                ]
            )

            rotulos = base_q.mark_text(
                align="left",
                dx=6,
                fontSize=12
            ).encode(
                text="rotulo:N"
            )

            st.altair_chart(

                (barras + rotulos).properties(
                    height=max(
                        300,
                        34 * len(q)
                    )
                ),

                use_container_width=True
            )

            st.caption(
                "Faixas de cor definidas para facilitar "
                "a leitura; não são limites oficiais do SUS."
            )

            if not tem_validos("data_notificacao"):

                st.warning(
                    "A Gold não contém datas de notificação "
                    "válidas neste recorte. Verifique os "
                    "formatos originais e a conversão na Silver."
                )

            tabela(
                q[[
                    "variavel",
                    "validos",
                    "nao_validos",
                    "total_registros",
                    "percentual_preenchimento"
                ]],
                "qualidade"
            )

# ==================================================
# RODAPÉ
# ==================================================

st.divider()

st.caption(
    "Metodologia: contagem de registros, não "
    "incidência ou risco populacional. "
    "Óbitos por SRAG: EVOLUCAO = 2. "
    "Fonte: Portal de Dados Abertos do SUS."
)

st.caption(
    "Gold gerada em " + m["gerado_em"]
)