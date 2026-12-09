"""Gasto por aluno e IDEB nos municípios do Rio Grande do Norte (2013-2023).

Painel interativo que acompanha o artigo. Lê apenas arquivos gerados pelos
scripts do repositório (dados/processados e resultados/tabelas).

Para rodar localmente:  streamlit run streamlit_app.py
"""
import json
from pathlib import Path

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import statsmodels.formula.api as smf
import streamlit as st

RAIZ = Path(__file__).parent
PROC = RAIZ / "dados" / "processados"
TAB = RAIZ / "resultados" / "tabelas"
ANOS = [2013, 2015, 2017, 2019, 2021, 2023]

AZUL = "#1F5A96"
AZUL_CLARO = "#C9DDF0"
CINZA = "#9CA3AF"
TINTA = "#1F2937"
DESTAQUE = "#C2410C"

st.set_page_config(page_title="Gasto por aluno e IDEB no RN", page_icon="📊", layout="wide")


# ----------------------------------------------------------------------------- dados
@st.cache_data
def carregar():
    amostra = pd.read_csv(PROC / "amostra_final.csv")
    painel = pd.read_csv(PROC / "painel_rn_2013_2023.csv")
    dic = pd.read_csv(RAIZ / "dados" / "dicionario_dados.csv")
    with open(TAB / "resultados.json", encoding="utf-8") as f:
        res = json.load(f)
    tabelas = {p.stem: pd.read_csv(p) for p in TAB.glob("*.csv")}
    return amostra, painel, dic, res, tabelas


amostra, painel, dic, res, tabelas = carregar()


def br(x, casas=2):
    """Formata número no padrão brasileiro."""
    s = f"{x:,.{casas}f}"
    return s.replace(",", "X").replace(".", ",").replace("X", ".")


def estilo(fig, altura=380, titulo=None):
    fig.update_layout(
        height=altura, margin=dict(l=10, r=10, t=50 if titulo else 20, b=10),
        title=dict(text=titulo, x=0, font=dict(size=15, color=TINTA)) if titulo else None,
        plot_bgcolor="white", paper_bgcolor="white", font=dict(color=TINTA, size=13),
        hoverlabel=dict(bgcolor="white"), separators=",.", showlegend=False,
    )
    fig.update_xaxes(showgrid=False, linecolor=CINZA, ticks="outside", tickcolor=CINZA)
    fig.update_yaxes(gridcolor="#E5E7EB", zeroline=False, linecolor=CINZA)
    return fig


def estimar(formula, dados):
    return smf.ols(formula, dados).fit(
        cov_type="cluster", cov_kwds={"groups": dados.cod_ibge, "df_correction": True}, use_t=True)


# ----------------------------------------------------------------------------- cabeçalho
st.title("Gasto por aluno e desempenho no IDEB")
st.caption("Anos iniciais do ensino fundamental, rede municipal · 167 municípios do Rio Grande do Norte · "
           "edições de 2013 a 2023 · valores em reais de 2023 (IPCA)")

aba_geral, aba_explorar, aba_mun, aba_modelos, aba_simular, aba_dados = st.tabs(
    ["Visão geral", "Explorar os dados", "Município", "Modelos", "Reestimar", "Dados e método"])

# ----------------------------------------------------------------------------- visão geral
with aba_geral:
    b3 = res["modelos"]["M3"]
    c = st.columns(4)
    c[0].metric("Observações (município-ano)", br(len(amostra), 0))
    c[1].metric("Municípios", br(amostra.cod_ibge.nunique(), 0))
    c[2].metric("IDEB médio", br(amostra.ideb.mean()))
    c[3].metric("Gasto médio por aluno", "R$ " + br(amostra.gasto_aluno_r2023.mean(), 0))

    st.info(
        f"**Resultado principal.** Em nenhum dos três modelos o gasto por aluno tem associação "
        f"estatisticamente significativa com o IDEB a 5%. No modelo com efeitos fixos de município, "
        f"o coeficiente é positivo ({br(b3['b'], 3)}; p = {br(b3['p'], 3)}): 10% a mais de gasto "
        f"se associam a cerca de {br(b3['b'] * np.log(1.1), 3)} ponto no IDEB, efeito pequeno e só "
        f"significativo a 10%. O nível socioeconômico (INSE) e a formação docente (AFD) explicam "
        f"mais das diferenças entre municípios."
    )

    med = amostra.groupby("ano").agg(ideb=("ideb", "mean"), gasto=("gasto_aluno_r2023", "mean"),
                                     n=("ideb", "size")).reset_index()
    col1, col2 = st.columns(2)
    for col, var, tit, fmt in [(col1, "ideb", "IDEB médio por edição", lambda v: br(v)),
                               (col2, "gasto", "Gasto médio por aluno (R$ de 2023)",
                                lambda v: "R$ " + br(v, 0))]:
        fig = go.Figure(go.Scatter(
            x=med.ano, y=med[var], mode="lines+markers+text",
            line=dict(color=AZUL, width=2), marker=dict(size=9, color=AZUL, line=dict(color="white", width=2)),
            text=[fmt(v) for v in med[var]],
            textposition=["bottom center" if 0 < i < len(med) - 1 and v < med[var].iloc[i + 1] and v < med[var].iloc[i - 1]
                          else "top center" for i, v in enumerate(med[var])],
            customdata=med.n, hovertemplate="%{x}<br>%{text}<br>n = %{customdata}<extra></extra>"))
        fig.update_xaxes(tickvals=ANOS)
        col.plotly_chart(estilo(fig, 340, tit), width="stretch")

    st.subheader("Municípios com IDEB divulgado e na amostra final")
    t1 = tabelas["tab1_amostra"].rename(columns={"edicao": "Edição", "com_ideb": "Com IDEB divulgado",
                                                 "amostra_final": "Na amostra final"})
    st.dataframe(t1, hide_index=True, width="content")
    st.caption("Saem da amostra 36 observações sem Contas Anuais no Finbra e 6 com gasto inferior a 25% "
               "da mediana estadual do ano. A edição de 2021 foi aplicada durante a pandemia, com menor "
               "participação no Saeb.")

# ----------------------------------------------------------------------------- explorar
with aba_explorar:
    f1, f2, f3 = st.columns([3, 2, 3])
    anos_sel = f1.multiselect("Edições", ANOS, default=ANOS, placeholder="Escolha as edições")
    eixo_x = f2.selectbox("Variável no eixo horizontal",
                          ["Gasto por aluno (R$ de 2023)", "PIB per capita (R$ de 2023)", "INSE", "AFD grupo 1 (%)"])
    destaque = f3.multiselect("Destacar municípios", sorted(amostra.municipio.unique()), max_selections=5,
                              placeholder="Escolha até 5 municípios")
    col_x = {"Gasto por aluno (R$ de 2023)": "gasto_aluno_r2023", "PIB per capita (R$ de 2023)": "pibpc_r2023",
             "INSE": "inse_2023", "AFD grupo 1 (%)": "afd_ai_g1"}[eixo_x]
    log_x = col_x in ("gasto_aluno_r2023", "pibpc_r2023")
    d = amostra[amostra.ano.isin(anos_sel)]

    if d.empty:
        st.warning("Selecione ao menos uma edição.")
    else:
        base = d[~d.municipio.isin(destaque)]
        fig = go.Figure(go.Scatter(
            x=base[col_x], y=base.ideb, mode="markers", name="Municípios",
            marker=dict(size=8, color=AZUL, opacity=0.45, line=dict(color="white", width=1)),
            customdata=np.stack([base.municipio, base.ano], axis=1),
            hovertemplate="<b>%{customdata[0]}</b> (%{customdata[1]})<br>" + eixo_x +
                          ": %{x:,.2f}<br>IDEB: %{y:.1f}<extra></extra>"))
        xs = np.log(d[col_x]) if log_x else d[col_x]
        b1, b0 = np.polyfit(xs, d.ideb, 1)
        grade = np.linspace(xs.min(), xs.max(), 50)
        fig.add_trace(go.Scatter(x=np.exp(grade) if log_x else grade, y=b0 + b1 * grade, mode="lines",
                                 line=dict(color=TINTA, width=2), hoverinfo="skip"))
        for m in destaque:
            dm = d[d.municipio == m].sort_values("ano")
            fig.add_trace(go.Scatter(
                x=dm[col_x], y=dm.ideb, mode="markers+lines+text", text=[f"{m} {a}" if i == len(dm) - 1 else ""
                                                                       for i, a in enumerate(dm.ano)],
                textposition="top right", line=dict(color=DESTAQUE, width=1.5),
                marker=dict(size=10, color=DESTAQUE, line=dict(color="white", width=2)),
                customdata=dm.ano, hovertemplate=f"<b>{m}</b> (%{{customdata}})<br>IDEB: %{{y:.1f}}<extra></extra>"))
        if log_x:
            marcas = [2000, 3000, 5000, 7000, 10000, 15000, 20000, 30000, 50000, 70000, 100000, 200000, 300000]
            lo_x, hi_x = d[col_x].min(), d[col_x].max()
            ticks = [t for t in marcas if lo_x * 0.9 <= t <= hi_x * 1.1]
            fig.update_xaxes(type="log", tickvals=ticks, ticktext=[br(t, 0) for t in ticks])
        fig.update_xaxes(title=eixo_x + (" (escala log)" if log_x else ""))
        fig.update_yaxes(title="IDEB")
        r = np.corrcoef(xs, d.ideb)[0, 1]
        st.plotly_chart(estilo(fig, 470, f"IDEB contra {eixo_x} · r = {br(r, 3)} · n = {len(d)}"),
                        width="stretch")
        st.caption("Cada ponto é um município em uma edição. A reta é o ajuste de MQO simples "
                   + ("em ln(x). " if log_x else ". ") + "A correlação simples não controla ano nem outros fatores.")

        fig = go.Figure()
        for a in anos_sel:
            v = d[d.ano == a].gasto_aluno_r2023
            fig.add_trace(go.Box(y=v, name=str(a), marker=dict(color=AZUL, size=4), line=dict(color=AZUL),
                                 fillcolor=AZUL_CLARO, boxpoints="outliers",
                                 hovertemplate="R$ %{y:,.0f}<extra></extra>"))
        fig.update_yaxes(title="Gasto por aluno (R$ de 2023)")
        st.plotly_chart(estilo(fig, 380, "Distribuição do gasto por aluno em cada edição"), width="stretch")

        st.download_button("Baixar a seleção (CSV)", d.to_csv(index=False).encode("utf-8"),
                           "amostra_filtrada.csv", "text/csv")

# ----------------------------------------------------------------------------- município
with aba_mun:
    nomes = sorted(painel.municipio.unique())
    mun = st.selectbox("Município", nomes, index=nomes.index("Natal") if "Natal" in nomes else 0)
    dm = painel[painel.municipio == mun].sort_values("ano")
    mediana = painel[painel.ideb.notna()].groupby("ano")[["ideb", "gasto_aluno_r2023"]].median()

    c = st.columns(4)
    ult = dm.dropna(subset=["ideb"]).tail(1)
    if not ult.empty:
        u = ult.iloc[0]
        c[0].metric(f"IDEB {int(u.ano)}", br(u.ideb, 1), delta=br(u.ideb - mediana.loc[u.ano, "ideb"], 1) + " vs. mediana",
                    delta_color="normal")
    c[1].metric("INSE 2023", br(dm.inse_2023.iloc[0], 2))
    c[2].metric("AFD grupo 1 em 2023", br(dm[dm.ano == 2023].afd_ai_g1.iloc[0], 1) + "%")
    c[3].metric("Matrículas municipais (EF, 2023)", br(dm[dm.ano == 2023].mat_ef_mun.iloc[0], 0))

    col1, col2 = st.columns(2)
    for col, var, tit, fmt in [(col1, "ideb", "IDEB", ".1f"), (col2, "gasto_aluno_r2023", "Gasto por aluno (R$ de 2023)", ",.0f")]:
        fig = go.Figure()
        fig.add_trace(go.Scatter(x=mediana.index, y=mediana[var], mode="lines", name="Mediana do RN",
                                 line=dict(color=CINZA, width=2, dash="dot"),
                                 hovertemplate="Mediana do RN: %{y:" + fmt + "}<extra></extra>"))
        fig.add_trace(go.Scatter(x=dm.ano, y=dm[var], mode="lines+markers", name=mun,
                                 line=dict(color=AZUL, width=2), marker=dict(size=9, line=dict(color="white", width=2)),
                                 hovertemplate=mun + ": %{y:" + fmt + "}<extra></extra>"))
        fig.update_xaxes(tickvals=ANOS)
        fig = estilo(fig, 340, tit)
        fig.update_layout(showlegend=True, legend=dict(orientation="h", y=-0.15), hovermode="x unified")
        col.plotly_chart(fig, width="stretch")
    st.caption("Edições sem ponto: IDEB não divulgado (participação insuficiente no Saeb) ou município "
               "sem Contas Anuais no Finbra.")
    st.dataframe(dm[["ano", "ideb", "nota", "rend", "gasto_aluno_r2023", "pibpc_r2023", "afd_ai_g1", "mat_ef_mun"]]
                 .rename(columns={"ano": "Ano", "ideb": "IDEB", "nota": "Nota Saeb", "rend": "Rendimento",
                                  "gasto_aluno_r2023": "Gasto/aluno (R$ 2023)", "pibpc_r2023": "PIB pc (R$ 2023)",
                                  "afd_ai_g1": "AFD g1 (%)", "mat_ef_mun": "Matrículas EF"}),
                 hide_index=True, width="stretch",
                 column_config={"Gasto/aluno (R$ 2023)": st.column_config.NumberColumn(format="localized"),
                                "PIB pc (R$ 2023)": st.column_config.NumberColumn(format="localized"),
                                "Rendimento": st.column_config.NumberColumn(format="%.3f"),
                                "Nota Saeb": st.column_config.NumberColumn(format="%.2f")})

# ----------------------------------------------------------------------------- modelos
with aba_modelos:
    st.markdown(
        "Três modelos de MQO, todos com dummies de ano e erros-padrão robustos agrupados por município "
        "(166 graus de liberdade):\n"
        "- **M1**: IDEB contra ln(gasto por aluno);\n"
        "- **M2**: acrescenta ln(PIB per capita), INSE e AFD;\n"
        "- **M3**: acrescenta efeitos fixos de município (o INSE, constante no tempo, é absorvido por eles).")

    rob = tabelas["tab6_robustez"]
    cen = list(dict.fromkeys(rob.cenario))
    fig = go.Figure()
    y_rot, y_pos = [], []
    pos = 0
    for k in ["M1", "M2", "M3"]:
        for cn in cen:
            r = rob[(rob.modelo == k) & (rob.cenario == cn)].iloc[0]
            principal = cn == "Principal"
            fig.add_trace(go.Scatter(
                x=[r.ic_inf, r.ic_sup], y=[pos, pos], mode="lines",
                line=dict(color=AZUL if principal else CINZA, width=3 if principal else 2), hoverinfo="skip"))
            fig.add_trace(go.Scatter(
                x=[r.b], y=[pos], mode="markers",
                marker=dict(size=11 if principal else 8, color=AZUL if principal else CINZA,
                            line=dict(color="white", width=2)),
                hovertemplate=f"{k} · {cn}<br>β1 = {br(r.b, 3)}<br>IC 95%: [{br(r.ic_inf, 3)}; {br(r.ic_sup, 3)}]"
                              f"<br>p = {br(r.p, 3)} · n = {int(r.n)}<extra></extra>"))
            y_rot.append(f"{k} · {cn}")
            y_pos.append(pos)
            pos -= 1
        pos -= 0.6
    fig.add_vline(x=0, line=dict(color=TINTA, width=1, dash="dash"))
    fig.update_yaxes(tickvals=y_pos, ticktext=y_rot, showgrid=False)
    fig.update_xaxes(title="Coeficiente de ln(gasto por aluno), com intervalo de confiança de 95%")
    st.plotly_chart(estilo(fig, 520, "β1 em cada modelo e verificação de robustez"), width="stretch")
    st.caption("Intervalos que cruzam a linha tracejada indicam que não se rejeita H0: β1 = 0 a 5%. "
               "Em destaque, a amostra principal.")

    reg = tabelas["tab4_regressoes"]
    larga = reg.assign(cel=lambda t: t.coef.map(lambda v: br(v, 3)) +
                       t.p.map(lambda p: "***" if p < 0.01 else "**" if p < 0.05 else "*" if p < 0.1 else "") +
                       " (" + t.ep.map(lambda v: br(v, 3)) + ")")
    larga = larga.pivot(index="variavel", columns="modelo", values="cel").fillna("—")
    ordem = ["ln(gasto por aluno)", "ln(PIB per capita)", "INSE", "AFD grupo 1 (%)"] + \
            [f"Ano {a}" for a in ANOS[1:]] + ["Constante"]
    larga = larga.reindex([o for o in ordem if o in larga.index])
    rodape = pd.DataFrame({k: [br(res["modelos"][k]["r2"], 3), str(res["modelos"][k]["n"]),
                               "Sim" if k == "M3" else "Não"] for k in ["M1", "M2", "M3"]},
                          index=["R²", "Observações", "Efeitos fixos de município"])
    st.subheader("Coeficientes estimados")
    st.dataframe(pd.concat([larga, rodape]), width="stretch")
    st.caption("Erro-padrão entre parênteses. *** p < 0,01; ** p < 0,05; * p < 0,10. "
               f"No M3, a constante não é reportada e o R² within é {br(res['modelos']['M3']['r2_within'], 3)}.")

    c1, c2 = st.columns(2)
    with c1:
        st.subheader("Testes de hipóteses")
        t5 = tabelas["tab5_testes"].copy()
        t5["estatistica"] = t5.estatistica.map(lambda v: br(v, 3))
        t5["p"] = t5.p.map(lambda v: "< 0,001" if v < 0.001 else br(v, 3))
        st.dataframe(t5.rename(columns={"modelo": "Modelo", "teste": "Teste", "estatistica": "Estatística",
                                        "gl": "gl", "p": "Valor-p"}), hide_index=True, width="stretch")
    with c2:
        st.subheader("Diagnóstico")
        vif = pd.DataFrame({"Variável": ["ln(gasto)", "ln(PIB pc)", "INSE", "AFD"],
                            "VIF": [br(v, 3) for v in res["vif"].values()]})
        st.dataframe(vif, hide_index=True)
        st.markdown(
            f"- Shapiro-Wilk dos resíduos do M2: p = {br(res['shapiro_p_residuos_M2'], 4)}; "
            f"com n = 859, a inferência se apoia no teorema central do limite e nos erros robustos.\n"
            f"- Observações influentes (Cook > 4/n): {res['n_influentes_cook']}.\n"
            f"- F dos efeitos fixos: {br(res['F_efeitos_fixos']['F'], 2)} (p < 0,001).")

# ----------------------------------------------------------------------------- reestimar
with aba_simular:
    st.markdown("Reestime a relação entre gasto e IDEB com outras escolhas de amostra e de controles. "
                "Os modelos rodam aqui mesmo, sobre a amostra final do artigo.")
    c1, c2, c3 = st.columns([3, 3, 2])
    anos_r = c1.multiselect("Edições incluídas", ANOS, default=ANOS, key="anos_r")
    balanceado = c1.checkbox("Só municípios presentes em todas as edições incluídas")
    controles = c2.multiselect("Controles", ["ln(PIB per capita)", "INSE", "AFD grupo 1 (%)"],
                               default=["ln(PIB per capita)", "INSE", "AFD grupo 1 (%)"])
    ef = c3.checkbox("Efeitos fixos de município", value=False,
                     help="Compara cada município com ele mesmo ao longo do tempo. O INSE sai do modelo.")
    dummies = c3.checkbox("Dummies de ano", value=True)

    dr = amostra[amostra.ano.isin(anos_r)].copy()
    if balanceado and len(anos_r):
        dr = dr[dr.groupby("cod_ibge").ano.transform("count") == len(anos_r)]
    mapa = {"ln(PIB per capita)": "lnpib", "INSE": "inse_2023", "AFD grupo 1 (%)": "afd_ai_g1"}
    termos = ["lngasto"] + [mapa[c] for c in controles if not (ef and c == "INSE")]
    if dummies and len(anos_r) > 1:
        termos.append("C(ano)")
    if ef:
        termos.append("C(cod_ibge)")
    formula = "ideb ~ " + " + ".join(termos)

    if len(dr) < 30 or dr.cod_ibge.nunique() < 10:
        st.warning("Amostra pequena demais para estimar. Inclua mais edições.")
    elif ef and len(anos_r) < 2:
        st.warning("Com efeitos fixos de município, inclua ao menos duas edições.")
    else:
        m = estimar(formula, dr)
        lo, hi = m.conf_int().loc["lngasto"]
        b, p = m.params["lngasto"], m.pvalues["lngasto"]
        k = st.columns(4)
        k[0].metric("β1 de ln(gasto)", br(b, 3))
        k[1].metric("Intervalo de 95%", f"[{br(lo, 3)}; {br(hi, 3)}]")
        k[2].metric("Valor-p", br(p, 3))
        k[3].metric("n / municípios", f"{int(m.nobs)} / {dr.cod_ibge.nunique()}")
        sig = "é" if p < 0.05 else "não é"
        msg = (f"Com essas escolhas, 10% a mais de gasto por aluno se associam a uma variação de "
               f"{br(b * np.log(1.1), 3)} ponto no IDEB. A associação **{sig}** estatisticamente "
               f"significativa a 5%.")
        if p < 0.05:
            st.success(msg)
        else:
            st.info(msg)
        with st.expander("Ver a especificação e todos os coeficientes"):
            st.code(formula.replace("C(cod_ibge)", "efeito fixo de município"), language="text")
            tab = pd.DataFrame({"coef": m.params, "ep": m.bse, "t": m.tvalues, "p": m.pvalues})
            st.dataframe(tab[~tab.index.str.startswith("C(cod_ibge)")].round(4), width="stretch")

# ----------------------------------------------------------------------------- dados
with aba_dados:
    st.subheader("Fontes")
    st.markdown(
        "- **Inep**: IDEB por município e rede (divulgação de 2025, edições de 2013 a 2023); Indicador de "
        "Adequação da Formação Docente (AFD); INSE 2023; Sinopses Estatísticas do Censo Escolar (tabela 1.14).\n"
        "- **STN, Finbra/Siconfi**: despesa liquidada na subfunção 12.361 (Ensino Fundamental), DCA Anexo I-E.\n"
        "- **IBGE**: PIB dos Municípios (Sidra 5938), população (Censos 2010 e 2022 e estimativa de 2024) e IPCA.")
    st.subheader("Dicionário de variáveis")
    st.dataframe(dic, hide_index=True, width="stretch")
    c1, c2 = st.columns(2)
    c1.download_button("Baixar o painel completo (1.002 linhas)", painel.to_csv(index=False).encode("utf-8"),
                       "painel_rn_2013_2023.csv", "text/csv")
    c2.download_button("Baixar a amostra final (859 linhas)", amostra.to_csv(index=False).encode("utf-8"),
                       "amostra_final.csv", "text/csv")
    st.caption("Todos os números deste painel são gerados pelos scripts do repositório (python run_all.py).")
