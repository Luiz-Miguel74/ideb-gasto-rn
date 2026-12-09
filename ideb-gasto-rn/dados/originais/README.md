# Arquivos originais (não versionados)

Estes arquivos são grandes e não vão para o GitHub. Só são necessários para refazer a etapa 1
(`scripts/01_extrair_originais.py`). Salve-os nesta pasta com exatamente estes nomes:

| Nome do arquivo | Onde baixar |
|---|---|
| `divulgacao_anos_iniciais_municipios_2025.xlsx` | Inep, *Resultados do IDEB*, "Anos Iniciais – Municípios" (arquivo zip de 2025): https://www.gov.br/inep/pt-br/areas-de-atuacao/pesquisas-estatisticas-e-indicadores/ideb/resultados |
| `AFD_MUNICIPIOS_2023.xlsx` | Inep, *Indicadores Educacionais*, "Adequação da Formação Docente" 2023, municípios: https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/indicadores-educacionais/adequacao-da-formacao-docente |
| `INSE_2023_municipios.xlsx` | Inep, *Indicador de Nível Socioeconômico* 2023, municípios: https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/indicadores-educacionais/nivel-socioeconomico |
| `Sinopse_Estatistica_da_Educacao_Basica_2023.xlsx` | Inep, *Sinopses Estatísticas da Educação Básica* 2023: https://www.gov.br/inep/pt-br/acesso-a-informacao/dados-abertos/sinopses-estatisticas/educacao-basica |
| `finbra_2013_RN.csv` | Siconfi, *Consultar Finbra*: exercício 2013, "Contas Anuais", "Despesas por Função (Anexo I-E)", escopo "Municípios do Estado – RN": https://siconfi.tesouro.gov.br/siconfi/pages/public/consulta_finbra/finbra_list.jsf |

Descompacte os arquivos zip do Inep e renomeie, se preciso, para os nomes da tabela.
Os extratos que o script gera a partir deles já estão em `dados/intermediarios/`.
