# =============================================================================
# Baixa gasto (Finbra/Siconfi), PIB e populacao (IBGE/Sidra) - municipios do RN
# Versao 2: cada etapa roda separada; se uma falhar, as outras continuam.
# =============================================================================

for (p in c("httr", "jsonlite")) if (!requireNamespace(p, quietly = TRUE)) install.packages(p)
library(httr); library(jsonlite)

cat("Pasta onde os arquivos serao salvos:", getwd(), "\n\n")

# Codigos IBGE dos 167 municipios do RN
mun_rn <- c(
  2400109, 2400208, 2400307, 2400406, 2400505, 2400604, 2400703, 2400802, 2400901, 2401008,
  2401107, 2401206, 2401305, 2401404, 2401453, 2401503, 2401602, 2401651, 2401701, 2401800,
  2401859, 2401909, 2402006, 2402105, 2402204, 2402303, 2402402, 2402501, 2402600, 2402709,
  2402808, 2402907, 2403004, 2403103, 2403202, 2403251, 2403301, 2403400, 2403509, 2403608,
  2403707, 2403756, 2403806, 2403905, 2404002, 2404101, 2404200, 2404309, 2404408, 2404507,
  2404606, 2404705, 2404804, 2404853, 2404903, 2405009, 2405108, 2405207, 2405306, 2405405,
  2405504, 2405603, 2405702, 2405801, 2405900, 2406007, 2406106, 2406155, 2406205, 2406304,
  2406403, 2406502, 2406601, 2406700, 2406809, 2406908, 2407005, 2407104, 2407203, 2407252,
  2407302, 2407401, 2407500, 2407609, 2407708, 2407807, 2407906, 2408003, 2408102, 2408201,
  2408300, 2408409, 2408508, 2408607, 2408706, 2408805, 2408904, 2408953, 2409100, 2409209,
  2409308, 2409332, 2409407, 2409506, 2409605, 2409704, 2409803, 2409902, 2410009, 2410108,
  2410207, 2410256, 2410306, 2410405, 2410504, 2410603, 2410702, 2410801, 2410900, 2411007,
  2411056, 2411106, 2411205, 2411403, 2411429, 2411502, 2411601, 2411700, 2411809, 2411908,
  2412005, 2412104, 2412203, 2412302, 2412401, 2412500, 2412559, 2412609, 2412708, 2412807,
  2412906, 2413003, 2413102, 2413201, 2413300, 2413359, 2413409, 2413508, 2413557, 2413607,
  2413706, 2413805, 2413904, 2414001, 2414100, 2414159, 2414209, 2414308, 2414407, 2414456,
  2414506, 2414605, 2414704, 2414753, 2414803, 2414902, 2415008
)

pega_json <- function(url, query = NULL) {
  r <- GET(url, query = query, timeout(90))
  if (status_code(r) != 200) stop("HTTP ", status_code(r), " em ", url)
  fromJSON(content(r, "text", encoding = "UTF-8"))
}

# ---------------------------------------------------------------------------
# ETAPA 1 - Finbra: despesa liquidada na subfuncao 12.361 (Ensino Fundamental)
# ---------------------------------------------------------------------------
etapa1 <- function() {
  anos <- c(2013, 2015, 2017, 2019, 2021, 2023)
  saida <- data.frame()
  falhas <- data.frame()
  n <- 0; total <- length(anos) * length(mun_rn)
  for (a in anos) for (cod in mun_rn) {
    n <- n + 1
    if (n %% 25 == 0) cat(sprintf("  Finbra: %d de %d\n", n, total))
    ok <- FALSE
    for (k in 1:3) {
      res <- try(pega_json("https://apidatalake.tesouro.gov.br/ords/siconfi/tt/dca",
                           list(an_exercicio = a, no_anexo = "DCA-Anexo I-E", id_ente = cod)),
                 silent = TRUE)
      if (!inherits(res, "try-error")) { ok <- TRUE; break }
      Sys.sleep(3 * k)
    }
    if (!ok) { falhas <- rbind(falhas, data.frame(cod_ibge = cod, ano = a)); next }
    it <- res$items
    if (length(it) == 0 || nrow(it) == 0) next
    sel <- it[grepl("12.361", it$conta, fixed = TRUE) & it$coluna == "Despesas Liquidadas", ]
    if (nrow(sel) > 0)
      saida <- rbind(saida, data.frame(cod_ibge = cod, ano = a, desp_ef_liquidada = sum(sel$valor)))
    Sys.sleep(0.2)
  }
  write.csv(saida, "finbra_ef_rn.csv", row.names = FALSE)
  if (nrow(falhas) > 0) write.csv(falhas, "finbra_falhas.csv", row.names = FALSE)
  cat("  Finbra OK:", nrow(saida), "linhas;", nrow(falhas), "consultas falharam\n")
}

# ---------------------------------------------------------------------------
# ETAPA 2 e 3 - Sidra (IBGE)
# ---------------------------------------------------------------------------
sidra <- function(caminho, nome) {
  x <- pega_json(paste0("https://apisidra.ibge.gov.br/values", caminho))
  x <- x[-1, ]
  d <- data.frame(cod_ibge = x$D1C, ano = x$D2C, valor = x$V)
  write.csv(d, nome, row.names = FALSE)
  cat("  ", nome, "OK:", nrow(d), "linhas\n")
}

etapa2 <- function() sidra("/t/5938/n6/in%20n3%2024/v/37/p/2013-2023", "pib_rn.csv")
etapa3 <- function() {
  sidra("/t/4709/n6/in%20n3%2024/v/93/p/2022", "pop_rn_censo2022.csv")
  sidra("/t/6579/n6/in%20n3%2024/v/9324/p/2024", "pop_rn_estim2024.csv")
  # Censo 2010: tabela 202 (populacao residente, total de sexo e situacao)
  x <- pega_json("https://apisidra.ibge.gov.br/values/t/202/n6/in%20n3%2024/v/93/p/2010/c1/0/c2/0")[-1, ]
  write.csv(data.frame(cod_ibge = x$D1C, pop2010 = x$V), "pop_rn_censo2010.csv", row.names = FALSE)
}

for (e in c("etapa1", "etapa2", "etapa3")) {
  cat("Rodando", e, "...\n")
  tryCatch(get(e)(), error = function(err) cat("  ERRO em", e, ":", conditionMessage(err), "\n"))
}
cat("\nFim. Envie os arquivos .csv gerados e, se houver, as mensagens de ERRO acima.\n")
