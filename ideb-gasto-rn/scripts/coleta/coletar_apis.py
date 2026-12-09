"""Etapa 0 - Coleta via API do Tesouro (Finbra/Siconfi) e do IBGE (Sidra).

Versão em Python do script R `R/baixar_dados_rn_v2.R`, que foi o usado na coleta
original. Grava em dados/intermediarios/:

    finbra_ef_rn_2015_2023.csv  despesa liquidada na subfunção 12.361 (DCA Anexo I-E)
    pib_rn.csv                  PIB municipal, 2013 a 2023 (Sidra 5938, variável 37)
    pop_rn_censo2010.csv        população residente no Censo 2010 (Sidra 202)
    pop_rn_censo2022.csv        população residente no Censo 2022 (Sidra 4709)
    pop_rn_estim2024.csv        estimativa de população de 2024 (Sidra 6579)

A API do Siconfi não tem o exercício de 2013; ele vem do CSV do Finbra (etapa 1).
Uso:  python coletar_apis.py            (tudo)
      python coletar_apis.py sidra      (só IBGE)
"""
import sys
import time
from pathlib import Path

import pandas as pd
import requests

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from config import INTERMEDIARIOS  # noqa: E402

SICONFI = "https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca"
SIDRA = "https://apisidra.ibge.gov.br/values"
ANOS_FINBRA = [2015, 2017, 2019, 2021, 2023]


def get_json(url, params=None, tentativas=3):
    for k in range(1, tentativas + 1):
        try:
            r = requests.get(url, params=params, timeout=90)
            r.raise_for_status()
            return r.json()
        except requests.RequestException as e:
            if k == tentativas:
                raise
            print(f"    tentativa {k} falhou ({e}); nova tentativa em {3 * k} s")
            time.sleep(3 * k)


def municipios_rn():
    url = "https://servicodados.ibge.gov.br/api/v1/localidades/estados/24/municipios"
    return sorted(m["id"] for m in get_json(url))


def finbra():
    cods = municipios_rn()
    linhas, falhas = [], []
    total, n = len(ANOS_FINBRA) * len(cods), 0
    for ano in ANOS_FINBRA:
        for cod in cods:
            n += 1
            if n % 25 == 0:
                print(f"  Finbra: {n} de {total}")
            try:
                itens = get_json(SICONFI, {"an_exercicio": ano, "no_anexo": "DCA-Anexo I-E", "id_ente": cod})["items"]
            except requests.RequestException:
                falhas.append({"cod_ibge": cod, "ano": ano})
                continue
            sel = [i["valor"] for i in itens
                   if "12.361" in i["conta"] and i["coluna"] == "Despesas Liquidadas"]
            if sel:
                linhas.append({"cod_ibge": cod, "ano": ano, "desp_ef_liquidada": sum(sel)})
            time.sleep(0.2)
    pd.DataFrame(linhas).to_csv(INTERMEDIARIOS / "finbra_ef_rn_2015_2023.csv", index=False)
    if falhas:
        pd.DataFrame(falhas).to_csv(INTERMEDIARIOS / "finbra_falhas.csv", index=False)
    print(f"  Finbra: {len(linhas)} linhas; {len(falhas)} consultas falharam")


def sidra(caminho, nome, colunas=("cod_ibge", "ano", "valor")):
    x = pd.DataFrame(get_json(SIDRA + caminho)[1:])  # a primeira linha é o cabeçalho
    if len(colunas) == 3:
        d = pd.DataFrame({"cod_ibge": x.D1C, "ano": x.D2C, "valor": x.V})
    else:
        d = pd.DataFrame({"cod_ibge": x.D1C, colunas[1]: x.V})
    d.to_csv(INTERMEDIARIOS / nome, index=False)
    print(f"  {nome}: {len(d)} linhas")


def ibge():
    sidra("/t/5938/n6/in%20n3%2024/v/37/p/2013-2023", "pib_rn.csv")
    sidra("/t/202/n6/in%20n3%2024/v/93/p/2010/c1/0/c2/0", "pop_rn_censo2010.csv", ("cod_ibge", "pop2010"))
    sidra("/t/4709/n6/in%20n3%2024/v/93/p/2022", "pop_rn_censo2022.csv")
    sidra("/t/6579/n6/in%20n3%2024/v/9324/p/2024", "pop_rn_estim2024.csv")


if __name__ == "__main__":
    alvo = sys.argv[1] if len(sys.argv) > 1 else "tudo"
    if alvo in ("tudo", "sidra"):
        print("IBGE/Sidra"); ibge()
    if alvo in ("tudo", "finbra"):
        print("STN/Siconfi"); finbra()
