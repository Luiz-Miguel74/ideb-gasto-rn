"""Roda o pipeline completo, do extrato dos dados às tabelas e figuras.

Uso:  python run_all.py
A etapa 1 só refaz os extratos se os arquivos originais estiverem em dados/originais/;
caso contrário, usa os extratos já versionados em dados/intermediarios/.
"""
import subprocess
import sys
from pathlib import Path

SCRIPTS = Path(__file__).parent / "scripts"
for etapa in ["01_extrair_originais.py", "02_montar_painel.py", "03_modelos.py", "04_figuras.py"]:
    print(f"\n=== {etapa} ===", flush=True)
    subprocess.run([sys.executable, etapa], cwd=SCRIPTS, check=True)
print("\nPipeline concluído. Veja resultados/tabelas e resultados/figuras.")
