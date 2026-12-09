# Gasto por aluno e desempenho no IDEB: os 167 municípios do Rio Grande do Norte (2013–2023)

Repositório do trabalho da disciplina **Estatística Econômica II** (Curso de Ciências Econômicas, UFRN, 2026),
ministrada pelo professor Me. Gabriel Antony Leal de Miranda.

**Autores:** Álvaro Guilherme Oliveira Targino da Silva · Emilly Ketlyn Lopes da Costa ·
Luiz Miguel Batista de Oliveira · Maria Júlia Augusto Correa

**Pergunta.** Os municípios potiguares que gastam mais por aluno no ensino fundamental têm IDEB mais alto nos
anos iniciais da rede municipal, mesmo depois de considerar o PIB per capita, o nível socioeconômico dos alunos
(INSE) e a formação docente (AFD)?

**Resposta curta.** Não a 5%. Em um painel de 859 observações município-ano, o coeficiente de ln(gasto por aluno)
é −0,121 (p = 0,327) no modelo simples, −0,010 (p = 0,923) com controles e 0,154 (p = 0,079) com efeitos fixos de
município. O INSE e a AFD respondem por boa parte das diferenças de IDEB entre municípios.

Todos os números, tabelas e figuras do artigo são gerados pelos scripts deste repositório.

\---

## Estrutura

```
ideb-gasto-rn/
├── streamlit\_app.py            # painel interativo (Streamlit)
├── run\_all.py                  # roda o pipeline inteiro
├── requirements.txt
├── scripts/
│   ├── config.py               # caminhos, edições e IPCA
│   ├── 01\_extrair\_originais.py # Inep/STN originais -> extratos do RN
│   ├── 02\_montar\_painel.py     # painel município-ano e amostra final
│   ├── 03\_modelos.py           # descritivas, correlações, MQO, testes, robustez
│   ├── 04\_figuras.py           # figuras do artigo (300 dpi)
│   └── coleta/
│       ├── coletar\_apis.py     # Finbra/Siconfi e Sidra/IBGE via API (Python)
│       └── R/                  # scripts R usados na coleta original
├── dados/
│   ├── originais/              # arquivos grandes do Inep/STN (não versionados; ver README da pasta)
│   ├── intermediarios/         # extratos do RN, versionados
│   ├── processados/            # painel\_rn\_2013\_2023.csv e amostra\_final.csv
│   └── dicionario\_dados.csv    # dicionário de variáveis
├── resultados/
│   ├── tabelas/                # tab1 a tab6 (CSV) e resultados.json
│   └── figuras/                # fig\_evolucao, fig\_boxplot\_gasto, fig\_dispersao
├── referencias/referencias.bib # referências em BibTeX (abnTeX2)
└── artigo/                     # capítulos em LaTeX e o PDF final
```

## Como reproduzir

Requer Python 3.10 ou mais recente.

```bash
git clone https://github.com/<Luiz-Miguel74>/ideb-gasto-rn.git
cd ideb-gasto-rn
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\\Scripts\\activate
pip install -r requirements.txt
python run\_all.py                # refaz painel, tabelas e figuras
streamlit run streamlit\_app.py   # abre o painel no navegador
```

O `run\_all.py` executa as etapas 1 a 4. Os extratos do RN já estão em `dados/intermediarios/`, então o pipeline roda
sem baixar nada. Para refazer a extração a partir dos arquivos oficiais, baixe-os para `dados/originais/`
(links em [`dados/originais/README.md`](dados/originais/README.md)) e rode de novo.

|Etapa|Script|Entrada|Saída|
|-|-|-|-|
|0|`scripts/coleta/coletar\_apis.py`|APIs da STN e do IBGE|`finbra\_ef\_rn\_2015\_2023.csv`, `pib\_rn.csv`, `pop\_rn\_\*.csv`|
|1|`01\_extrair\_originais.py`|planilhas do Inep e CSV do Finbra 2013|extratos do RN em `dados/intermediarios/`|
|2|`02\_montar\_painel.py`|`dados/intermediarios/`|painel (1.002 linhas) e amostra final (859 linhas)|
|3|`03\_modelos.py`|amostra final|tabelas 1 a 6 e `resultados.json`|
|4|`04\_figuras.py`|amostra final|3 figuras PNG|

A etapa 0 exige acesso à internet e leva alguns minutos (uma consulta por município e ano). Os extratos das
Sinopses e da AFD de 2013 a 2021 foram feitos com `scripts/coleta/R/extrair\_matriculas\_afd\_rn.R`, a partir dos
arquivos anuais do Inep.

## Dados

|Variável|Fonte|Observação|
|-|-|-|
|IDEB, anos iniciais, rede municipal|Inep, divulgação do IDEB por município (2025)|edições de 2013 a 2023|
|Despesa liquidada em Ensino Fundamental|STN, Finbra/Siconfi, DCA Anexo I-E, subfunção 12.361|exercícios de 2013 a 2023|
|Matrículas municipais (anos iniciais e finais)|Inep, Sinopse do Censo Escolar, tabela 1.14|denominador do gasto por aluno|
|PIB municipal|IBGE, Sidra 5938||
|População|IBGE, Censos 2010 e 2022 e estimativa de 2024|interpolação geométrica|
|AFD grupo 1, anos iniciais|Inep, Indicador de Adequação da Formação Docente||
|INSE 2023|Inep, Indicador de Nível Socioeconômico|constante no tempo|
|IPCA dez–dez|IBGE|valores em reais de 2023|

O significado e a unidade de cada coluna estão em [`dados/dicionario\_dados.csv`](dados/dicionario_dados.csv).

**Amostra.** Das 1.002 combinações município-edição, 901 têm IDEB divulgado. Saem 36 sem Contas Anuais no Finbra e
6 com gasto por aluno inferior a 25% da mediana estadual do ano, restando 859 observações dos 167 municípios
(82 presentes nas seis edições).

## Modelos

Mínimos Quadrados Ordinários com dummies de ano e erros-padrão robustos agrupados por município (166 graus de liberdade):

* **M1:** IDEB = β0 + β1 ln(gasto) + ano
* **M2:** M1 + ln(PIB per capita) + INSE + AFD
* **M3:** M2 com efeitos fixos de município (o INSE é absorvido)

||M1|M2|M3|
|-|-|-|-|
|β1, ln(gasto por aluno)|−0,121|−0,010|0,154\*|
|erro-padrão|(0,123)|(0,108)|(0,087)|
|valor-p|0,327|0,923|0,079|
|R²|0,175|0,357|0,820|

\* p < 0,10. A robustez (sem 2021, painel balanceado e sem observações influentes) está em
`resultados/tabelas/tab6\_robustez.csv` e na aba **Modelos** do painel.

## Painel Streamlit

O `streamlit\_app.py` tem seis abas: visão geral, exploração dos dados (dispersão e distribuição do gasto com
filtros), ficha de cada município, resultados dos modelos, reestimação interativa (escolha de edições, controles
e efeitos fixos) e dicionário com download das bases.

**Publicar no Streamlit Community Cloud:** em [share.streamlit.io](https://share.streamlit.io), entre com a conta
do GitHub, clique em *Create app*, escolha este repositório, a branch `main` e o arquivo `streamlit\_app.py`.

## Licença

Código sob licença MIT. Os dados são públicos e pertencem às fontes citadas (Inep, STN e IBGE).

