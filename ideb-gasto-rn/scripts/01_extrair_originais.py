"""Etapa 1 - Extrai do RN os dados dos arquivos originais do Inep e da STN.

Lê os arquivos colocados em dados/originais/ (ver README da pasta) e grava
extratos pequenos em dados/intermediarios/. Os extratos já estão versionados,
portanto esta etapa só é necessária para refazer a extração do zero; se um
arquivo original não for encontrado, a etapa correspondente é pulada.

Saídas:
    ideb_ai_rn.csv           IDEB, nota padronizada e rendimento, anos iniciais, rede municipal, 2013-2023
    afd_rn_2023.csv          % de docentes dos anos iniciais no grupo 1 da AFD, rede municipal, 2023
    inse_rn_2023.csv         INSE médio da rede municipal (localização total), 2023
    matriculas_rn_2023.csv   matrículas municipais nos anos iniciais e finais (Sinopse 2023, tab. 1.14)
    finbra_ef_rn_2013.csv    despesa liquidada na subfunção 12.361 (Finbra, exercício 2013)
"""
import pandas as pd
from config import ORIGINAIS, INTERMEDIARIOS, ANOS

RN = (2400000, 2500000)


def no_rn(cod):
    cod = pd.to_numeric(cod, errors="coerce")
    return cod.between(*RN, inclusive="left")


def ideb():
    f = ORIGINAIS / "divulgacao_anos_iniciais_municipios_2025.xlsx"
    if not f.exists():
        return print(f"  [pulado] {f.name} não encontrado")
    d = pd.read_excel(f, header=9)
    d = d[no_rn(d.CO_MUNICIPIO) & (d.REDE == "Municipal")]
    linhas = []
    for a in ANOS:
        linhas.append(pd.DataFrame({
            "cod_ibge": d.CO_MUNICIPIO.astype(int), "municipio": d.NO_MUNICIPIO, "ano": a,
            "ideb": pd.to_numeric(d[f"VL_OBSERVADO_{a}"], errors="coerce"),
            "nota": pd.to_numeric(d[f"VL_NOTA_MEDIA_{a}"], errors="coerce"),
            "rend": pd.to_numeric(d[f"VL_INDICADOR_REND_{a}"], errors="coerce"),
        }))
    out = pd.concat(linhas).sort_values(["ano", "cod_ibge"])
    out.to_csv(INTERMEDIARIOS / "ideb_ai_rn.csv", index=False)
    print(f"  IDEB: {len(out)} linhas, {out.ideb.notna().sum()} com IDEB divulgado")


def afd():
    f = ORIGINAIS / "AFD_MUNICIPIOS_2023.xlsx"
    if not f.exists():
        return print(f"  [pulado] {f.name} não encontrado")
    d = pd.read_excel(f, header=10)
    d = d[no_rn(d.CO_MUNICIPIO) & (d.NO_CATEGORIA == "Total") & (d.NO_DEPENDENCIA == "Municipal")]
    out = pd.DataFrame({"cod_ibge": d.CO_MUNICIPIO.astype(int),
                        "afd_ai_g1": pd.to_numeric(d.FUN_AI_CAT_1, errors="coerce")})
    out.to_csv(INTERMEDIARIOS / "afd_rn_2023.csv", index=False)
    print(f"  AFD 2023: {len(out)} municípios")


def inse():
    f = ORIGINAIS / "INSE_2023_municipios.xlsx"
    if not f.exists():
        return print(f"  [pulado] {f.name} não encontrado")
    d = pd.read_excel(f)
    # TP_TIPO_REDE 3 = municipal; TP_LOCALIZACAO 0 = total (urbana + rural)
    d = d[no_rn(d.CO_MUNICIPIO) & (d.TP_TIPO_REDE == 3) & (d.TP_LOCALIZACAO == 0)]
    out = pd.DataFrame({"cod_ibge": d.CO_MUNICIPIO.astype(int), "inse_2023": d.MEDIA_INSE,
                        "inse_n_alunos": d.QTD_ALUNOS_INSE})
    out.to_csv(INTERMEDIARIOS / "inse_rn_2023.csv", index=False)
    print(f"  INSE 2023: {len(out)} municípios")


def matriculas_2023():
    f = ORIGINAIS / "Sinopse_Estatistica_da_Educacao_Basica_2023.xlsx"
    if not f.exists():
        return print(f"  [pulado] {f.name} não encontrado")
    import openpyxl
    wb = openpyxl.load_workbook(f, read_only=True, data_only=True)
    aba = next(s for s in wb.sheetnames if s.strip().endswith("1.14"))
    d = pd.DataFrame(wb[aba].values)
    d = d[no_rn(d[3])]
    # colunas 8 e 13: rede municipal nos anos iniciais e nos anos finais
    num = lambda c: pd.to_numeric(d[c], errors="coerce").fillna(0).astype(int)
    out = pd.DataFrame({"cod_ibge": pd.to_numeric(d[3]).astype(int), "ano": 2023,
                        "mat_ai_mun": num(8), "mat_af_mun": num(13)})
    out.to_csv(INTERMEDIARIOS / "matriculas_rn_2023.csv", index=False)
    print(f"  Matrículas 2023: {len(out)} municípios")


def finbra_2013():
    f = ORIGINAIS / "finbra_2013_RN.csv"
    if not f.exists():
        return print(f"  [pulado] {f.name} não encontrado")
    d = pd.read_csv(f, sep=";", skiprows=3, encoding="latin1", decimal=",")
    d = d[d.Conta.str.startswith("12.361") & (d.Coluna == "Despesas Liquidadas")]
    out = (d.groupby("Cod.IBGE", as_index=False).Valor.sum()
             .rename(columns={"Cod.IBGE": "cod_ibge", "Valor": "desp_ef_liquidada"}))
    out.insert(1, "ano", 2013)
    out.to_csv(INTERMEDIARIOS / "finbra_ef_rn_2013.csv", index=False)
    print(f"  Finbra 2013: {len(out)} municípios")


if __name__ == "__main__":
    print("Etapa 1 - extração dos arquivos originais")
    for etapa in (ideb, afd, inse, matriculas_2023, finbra_2013):
        etapa()
