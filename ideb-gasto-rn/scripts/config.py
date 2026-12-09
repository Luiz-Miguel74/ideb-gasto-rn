"""Configurações compartilhadas pelos scripts do projeto.

Todos os caminhos são relativos à raiz do repositório, de modo que o
pipeline roda em qualquer máquina sem ajustes.
"""
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]
ORIGINAIS = RAIZ / "dados" / "originais"          # arquivos baixados do Inep/STN (não versionados)
INTERMEDIARIOS = RAIZ / "dados" / "intermediarios"  # extratos do RN (versionados)
PROCESSADOS = RAIZ / "dados" / "processados"        # painel e amostra final (versionados)
TABELAS = RAIZ / "resultados" / "tabelas"
FIGURAS = RAIZ / "resultados" / "figuras"

ANOS = [2013, 2015, 2017, 2019, 2021, 2023]
ANO_BASE = 2023

# IPCA acumulado no ano (dezembro a dezembro), em %, fonte: IBGE (tabela 1737 do Sidra).
IPCA_DEZ_DEZ = {
    2014: 6.41, 2015: 10.67, 2016: 6.29, 2017: 2.95, 2018: 3.75,
    2019: 4.31, 2020: 4.52, 2021: 10.06, 2022: 5.79, 2023: 4.62,
}


def deflator(ano: int, base: int = ANO_BASE) -> float:
    """Fator que leva valores de dezembro de `ano` a reais de dezembro de `base`."""
    f = 1.0
    for a in range(ano + 1, base + 1):
        f *= 1 + IPCA_DEZ_DEZ[a] / 100
    return f


for _p in (ORIGINAIS, INTERMEDIARIOS, PROCESSADOS, TABELAS, FIGURAS):
    _p.mkdir(parents=True, exist_ok=True)
