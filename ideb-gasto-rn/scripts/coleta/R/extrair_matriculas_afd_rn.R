# Extrai do RN (rede municipal):
#  - matrículas de anos iniciais e finais (Sinopse, tabela 1.14), 2013-2021
#  - % de docentes dos anos iniciais no grupo 1 da AFD, 2013-2021
# Usa as pastas já descompactadas por inspecionar_sinopses_afd.R
library(readxl)
setwd("CAMINHO/DA/PASTA")  # ajuste para a pasta com os arquivos do Inep

arq <- list.files("extraidos", pattern = "\\.xlsx$", recursive = TRUE, full.names = TRUE)
arq <- arq[!grepl("^~", basename(arq))]

# ---- Matrículas (Sinopse, aba "Ensino Fundamental 1.14") ----
mat <- data.frame()
for (f in arq[grepl("Sinopse", arq, ignore.case = TRUE)]) {
  ano <- as.integer(regmatches(f, regexpr("20[12][0-9]", f)))
  d <- suppressMessages(read_excel(f, sheet = "Ensino Fundamental 1.14", col_names = FALSE))
  cod <- suppressWarnings(as.numeric(unlist(d[, 4])))
  rn <- !is.na(cod) & cod >= 2400000 & cod < 2500000
  num <- function(j) { v <- suppressWarnings(as.numeric(unlist(d[rn, j]))); v[is.na(v)] <- 0; v }
  mat <- rbind(mat, data.frame(cod_ibge = cod[rn], ano = ano,
                               mat_ai_mun = num(9), mat_af_mun = num(14)))
}
write.csv(mat, "matriculas_rn_2013_2021.csv", row.names = FALSE)
cat("Matrículas:", nrow(mat), "linhas\n"); print(table(mat$ano))

# ---- AFD (grupo 1, anos iniciais, rede municipal, localização total) ----
afd <- data.frame()
for (f in arq[grepl("AFD_MUNICIPIOS", arq)]) {
  ano <- as.integer(regmatches(basename(f), regexpr("20[12][0-9]", basename(f))))
  d <- suppressMessages(read_excel(f, col_names = FALSE, skip = 11))
  loc <- as.character(unlist(d[, 6])); dep <- as.character(unlist(d[, 7]))
  cod <- suppressWarnings(as.numeric(unlist(d[, 4])))
  sel <- !is.na(cod) & cod >= 2400000 & cod < 2500000 &
         grepl("^total$", trimws(loc), ignore.case = TRUE) &
         grepl("^municipal$", trimws(dep), ignore.case = TRUE)
  afd <- rbind(afd, data.frame(cod_ibge = cod[sel], ano = ano,
                               afd_ai_g1 = suppressWarnings(as.numeric(unlist(d[sel, 18])))))
}
write.csv(afd, "afd_rn_2013_2021.csv", row.names = FALSE)
cat("AFD:", nrow(afd), "linhas\n"); print(table(afd$ano))
