"""Etapa 2 - Monta o painel município-ano e a amostra final.

Entradas: dados/intermediarios/*.csv
Saídas:
    dados/processados/painel_rn_2013_2023.csv  167 municípios x 6 edições (1.002 linhas)
    dados/processados/amostra_final.csv        observações usadas nos modelos (859 linhas)
    resultados/tabelas/tab1_amostra.csv        IDEB divulgado e amostra final por edição
"""
import numpy as np
import pandas as pd
from config import INTERMEDIARIOS as I, PROCESSADOS, TABELAS, ANOS, deflator


def ler(nome, **kw):
    return pd.read_csv(I / nome, **kw)


# --- IDEB (base do painel: todos os municípios em todas as edições) -------------
painel = ler("ideb_ai_rn.csv")

# --- Despesa liquidada em Ensino Fundamental (Finbra, subfunção 12.361) ---------
finbra = pd.concat([ler("finbra_ef_rn_2013.csv"), ler("finbra_ef_rn_2015_2023.csv")])
painel = painel.merge(finbra, on=["cod_ibge", "ano"], how="left")

# --- PIB municipal (Sidra 5938, variável 37, mil R$) ----------------------------
# A API devolve as linhas de cada município em ordem cronológica (2013 a 2023).
pib = ler("pib_rn.csv").rename(columns={"valor": "pib_mil"})
pib["ano"] = pib.groupby("cod_ibge").cumcount() + 2013
painel = painel.merge(pib[["cod_ibge", "ano", "pib_mil"]], on=["cod_ibge", "ano"], how="left")

# --- População: interpolação geométrica entre os Censos 2010 e 2022 e, para 2023,
#     entre o Censo 2022 e a estimativa de 2024 ----------------------------------
p10 = ler("pop_rn_censo2010.csv").set_index("cod_ibge").pop2010
p22 = ler("pop_rn_censo2022.csv").set_index("cod_ibge").valor
p24 = ler("pop_rn_estim2024.csv").set_index("cod_ibge").valor
c = painel.cod_ibge
painel["pop"] = np.where(
    painel.ano <= 2022,
    p10.reindex(c).values * (p22.reindex(c).values / p10.reindex(c).values) ** ((painel.ano - 2010) / 12),
    p22.reindex(c).values * (p24.reindex(c).values / p22.reindex(c).values) ** ((painel.ano - 2022) / 2),
)

# --- Correção monetária (IPCA dez-dez, reais de 2023) ---------------------------
painel["defl"] = painel.ano.map(deflator)
painel["pibpc_r2023"] = painel.pib_mil * 1000 / painel["pop"] * painel.defl
painel["desp_ef_r2023"] = painel.desp_ef_liquidada * painel.defl

# --- Matrículas da rede municipal (Sinopse do Censo Escolar, tabela 1.14) -------
mat = pd.concat([ler("matriculas_rn_2013_2021.csv"), ler("matriculas_rn_2023.csv")])
painel = painel.merge(mat, on=["cod_ibge", "ano"], how="left")
painel["mat_ef_mun"] = painel.mat_ai_mun + painel.mat_af_mun

# --- Adequação da formação docente (grupo 1, anos iniciais, rede municipal) -----
afd = pd.concat([ler("afd_rn_2013_2021.csv"), ler("afd_rn_2023.csv").assign(ano=2023)])
painel = painel.merge(afd, on=["cod_ibge", "ano"], how="left")

# --- INSE 2023 (constante no tempo para cada município) -------------------------
painel = painel.merge(ler("inse_rn_2023.csv")[["cod_ibge", "inse_2023"]], on="cod_ibge", how="left")

# --- Variável de interesse: gasto por aluno do ensino fundamental municipal -----
# A subfunção 12.361 cobre anos iniciais e finais; por isso o denominador é a
# soma das matrículas municipais nas duas etapas.
painel["gasto_aluno_r2023"] = painel.desp_ef_r2023 / painel.mat_ef_mun

painel = painel.sort_values(["ano", "cod_ibge"]).reset_index(drop=True)
painel.to_csv(PROCESSADOS / "painel_rn_2013_2023.csv", index=False)
print(f"Painel: {len(painel)} linhas, {painel.cod_ibge.nunique()} municípios")

# --- Amostra final ---------------------------------------------------------------
# 1) só município-ano com IDEB divulgado; 2) exclusão listwise de quem não tem
# gasto; 3) gasto implausível (< 25% da mediana estadual do ano) é excluído.
d = painel[painel.ideb.notna()].copy()
d["med_ano"] = d.groupby("ano").gasto_aluno_r2023.transform("median")
d["implaus"] = d.gasto_aluno_r2023 < 0.25 * d.med_ano
sem_gasto = d.gasto_aluno_r2023.isna().sum()
implaus = int(d.implaus.sum())
d = d[~d.implaus].dropna(subset=["gasto_aluno_r2023", "pibpc_r2023", "afd_ai_g1", "inse_2023"])
d["lngasto"] = np.log(d.gasto_aluno_r2023)
d["lnpib"] = np.log(d.pibpc_r2023)
d.to_csv(PROCESSADOS / "amostra_final.csv", index=False)
print(f"Com IDEB: {painel.ideb.notna().sum()} | sem gasto: {sem_gasto} | implausíveis: {implaus} "
      f"| amostra final: {len(d)} obs., {d.cod_ibge.nunique()} municípios, "
      f"{(d.groupby('cod_ibge').ano.count() == len(ANOS)).sum()} em todas as edições")

tab = pd.DataFrame({
    "edicao": ANOS,
    "com_ideb": painel[painel.ideb.notna()].groupby("ano").size().reindex(ANOS).values,
    "amostra_final": d.groupby("ano").size().reindex(ANOS).values,
})
tab.loc[len(tab)] = ["Total", tab.com_ideb.sum(), tab.amostra_final.sum()]
tab.to_csv(TABELAS / "tab1_amostra.csv", index=False)
print(tab.to_string(index=False))
