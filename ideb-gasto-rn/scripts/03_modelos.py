"""Etapa 3 - Estatística descritiva, correlações, regressões, testes e robustez.

Entrada: dados/processados/amostra_final.csv
Saídas (resultados/tabelas/):
    tab2_descritivas.csv    média, desvio-padrão, mediana, mínimo, máximo e n
    tab3_correlacoes.csv    correlação de Pearson e valor-p entre as variáveis dos modelos
    tab4_regressoes.csv     coeficientes dos modelos 1 a 3 (erros agrupados por município)
    tab5_testes.csv         teste t de beta1, teste F global e teste F dos efeitos fixos
    tab6_robustez.csv       beta1 sem 2021, no painel balanceado e sem observações influentes
    medias_por_ano.csv      médias anuais (base da Figura 1)
    resultados.json         todos os números acima, para o app e para o texto do artigo

Modelos (MQO, dummies de ano, erros-padrão robustos agrupados por município, gl = G - 1):
    M1: IDEB = b0 + b1 ln(gasto) + ano
    M2: IDEB = b0 + b1 ln(gasto) + b2 ln(PIB pc) + b3 INSE + b4 AFD + ano
    M3: IDEB = b1 ln(gasto) + b2 ln(PIB pc) + b4 AFD + ano + efeito fixo de município
        (o INSE de 2023 é constante no tempo e é absorvido pelo efeito fixo)
"""
import json
import numpy as np
import pandas as pd
import statsmodels.formula.api as smf
from scipy import stats
from statsmodels.stats.outliers_influence import variance_inflation_factor
from config import PROCESSADOS, TABELAS, ANOS

d = pd.read_csv(PROCESSADOS / "amostra_final.csv")

FORMULAS = {
    "M1": "ideb ~ lngasto + C(ano)",
    "M2": "ideb ~ lngasto + lnpib + inse_2023 + afd_ai_g1 + C(ano)",
    "M3": "ideb ~ lngasto + lnpib + afd_ai_g1 + C(ano) + C(cod_ibge)",
}
NOMES = {"Intercept": "Constante", "lngasto": "ln(gasto por aluno)", "lnpib": "ln(PIB per capita)",
         "inse_2023": "INSE", "afd_ai_g1": "AFD grupo 1 (%)"}
NOMES.update({f"C(ano)[T.{a}]": f"Ano {a}" for a in ANOS})


def estimar(formula, dados):
    return smf.ols(formula, dados).fit(
        cov_type="cluster", cov_kwds={"groups": dados.cod_ibge, "df_correction": True}, use_t=True)


def resumo_b1(m, dados):
    lo, hi = m.conf_int().loc["lngasto"]
    return {"b": m.params["lngasto"], "ep": m.bse["lngasto"], "t": m.tvalues["lngasto"],
            "p": m.pvalues["lngasto"], "ic_inf": lo, "ic_sup": hi,
            "n": int(m.nobs), "municipios": int(dados.cod_ibge.nunique())}


res = {}

# --- Descritivas ------------------------------------------------------------------
VARS = {"ideb": "IDEB", "gasto_aluno_r2023": "Gasto por aluno (R$ de 2023)",
        "pibpc_r2023": "PIB per capita (R$ de 2023)", "inse_2023": "INSE", "afd_ai_g1": "AFD grupo 1 (%)"}
desc = d[list(VARS)].agg(["mean", "std", "median", "min", "max", "count"]).T
desc.index = [VARS[v] for v in desc.index]
desc.columns = ["media", "desvio_padrao", "mediana", "minimo", "maximo", "n"]
desc.round(3).to_csv(TABELAS / "tab2_descritivas.csv", index_label="variavel")
res["descritivas"] = desc.round(4).to_dict(orient="index")
res["cv_gasto"] = float(d.gasto_aluno_r2023.std() / d.gasto_aluno_r2023.mean())

medias = d.groupby("ano")[["ideb", "gasto_aluno_r2023", "pibpc_r2023", "afd_ai_g1"]].mean()
medias.round(3).to_csv(TABELAS / "medias_por_ano.csv")

# --- Correlações --------------------------------------------------------------------
cv = ["ideb", "lngasto", "lnpib", "inse_2023", "afd_ai_g1"]
linhas = []
for i, a in enumerate(cv):
    for b in cv[i + 1:]:
        r, p = stats.pearsonr(d[a], d[b])
        linhas.append({"var1": a, "var2": b, "r": r, "p": p})
cor = pd.DataFrame(linhas)
cor.round(4).to_csv(TABELAS / "tab3_correlacoes.csv", index=False)
res["correlacoes"] = cor.to_dict(orient="records")

# --- Regressões -----------------------------------------------------------------------
modelos = {k: estimar(f, d) for k, f in FORMULAS.items()}
tab = []
for k, m in modelos.items():
    for v in m.params.index:
        if v.startswith("C(cod_ibge)"):
            continue
        tab.append({"modelo": k, "variavel": NOMES.get(v, v), "coef": m.params[v],
                    "ep": m.bse[v], "t": m.tvalues[v], "p": m.pvalues[v]})
reg = pd.DataFrame(tab)
reg.round(4).to_csv(TABELAS / "tab4_regressoes.csv", index=False)

res["modelos"] = {}
testes = []
for k, m in modelos.items():
    nomes = [x for x in m.params.index if x != "Intercept" and not x.startswith("C(cod_ibge)")]
    ft = m.f_test(", ".join(f"{x} = 0" for x in nomes))
    info = resumo_b1(m, d) | {"r2": m.rsquared, "r2_aj": m.rsquared_adj,
                              "F": float(np.squeeze(ft.fvalue)), "F_p": float(np.squeeze(ft.pvalue)),
                              "F_gl": [int(ft.df_num), float(ft.df_denom)],
                              "coef": {NOMES.get(v, v): [m.params[v], m.bse[v], m.pvalues[v]]
                                       for v in m.params.index if not v.startswith("C(cod_ibge)")}}
    res["modelos"][k] = info
    testes.append({"modelo": k, "teste": "t de beta1 (H0: beta1 = 0)", "estatistica": info["t"],
                   "gl": f"{d.cod_ibge.nunique() - 1}", "p": info["p"]})
    testes.append({"modelo": k, "teste": "F global (regressores, sem EF)", "estatistica": info["F"],
                   "gl": f"{info['F_gl'][0]}; {info['F_gl'][1]:.0f}", "p": info["F_p"]})

# R2 within do M3 (variáveis centradas na média do município)
dm = d.copy()
for x in ["ideb", "lngasto", "lnpib", "afd_ai_g1"]:
    dm[x + "_w"] = dm[x] - dm.groupby("cod_ibge")[x].transform("mean")
res["modelos"]["M3"]["r2_within"] = smf.ols(
    "ideb_w ~ lngasto_w + lnpib_w + afd_ai_g1_w + C(ano)", dm).fit().rsquared

# Teste F de significância conjunta dos efeitos fixos (convencional)
mr = smf.ols("ideb ~ lngasto + lnpib + afd_ai_g1 + C(ano)", d).fit()
mu = smf.ols(FORMULAS["M3"], d).fit()
q = mu.df_model - mr.df_model
F_ef = ((mr.ssr - mu.ssr) / q) / (mu.ssr / mu.df_resid)
p_ef = stats.f.sf(F_ef, q, mu.df_resid)
res["F_efeitos_fixos"] = {"F": F_ef, "gl1": q, "gl2": mu.df_resid, "p": p_ef}
testes.append({"modelo": "M3", "teste": "F dos efeitos fixos de município", "estatistica": F_ef,
               "gl": f"{q:.0f}; {mu.df_resid:.0f}", "p": p_ef})
pd.DataFrame(testes).round(4).to_csv(TABELAS / "tab5_testes.csv", index=False)

# --- Diagnóstico -------------------------------------------------------------------------
X = d[["lngasto", "lnpib", "inse_2023", "afd_ai_g1"]].copy()
X.insert(0, "const", 1.0)
res["vif"] = {c: variance_inflation_factor(X.values, i) for i, c in enumerate(X.columns) if c != "const"}
m2_ols = smf.ols(FORMULAS["M2"], d).fit()
res["shapiro_p_residuos_M2"] = stats.shapiro(m2_ols.resid).pvalue
res["assimetria_residuos_M2"] = stats.skew(m2_ols.resid)
res["curtose_excesso_residuos_M2"] = stats.kurtosis(m2_ols.resid)
cook = m2_ols.get_influence().cooks_distance[0]
res["n_influentes_cook"] = int((cook > 4 / len(d)).sum())

# --- Robustez -------------------------------------------------------------------------------
cenarios = {
    "Principal": d,
    "Sem 2021": d[d.ano != 2021],
    "Painel balanceado": d[d.groupby("cod_ibge").ano.transform("count") == len(ANOS)],
    "Sem influentes (Cook > 4/n)": d[cook <= 4 / len(d)],
}
rob = []
for nome, dados in cenarios.items():
    for k, f in FORMULAS.items():
        rob.append({"cenario": nome, "modelo": k} | resumo_b1(estimar(f, dados.copy()), dados))
rob = pd.DataFrame(rob)
rob.round(4).to_csv(TABELAS / "tab6_robustez.csv", index=False)
res["robustez"] = rob.to_dict(orient="records")

with open(TABELAS / "resultados.json", "w", encoding="utf-8") as f:
    json.dump(res, f, ensure_ascii=False, indent=1, default=float)

print(rob.pivot(index="cenario", columns="modelo", values="b").round(3))
for k in FORMULAS:
    r = res["modelos"][k]
    print(f"{k}: b1 = {r['b']:.3f} (EP {r['ep']:.3f}; p = {r['p']:.3f}); R2 = {r['r2']:.3f}; n = {r['n']}")
