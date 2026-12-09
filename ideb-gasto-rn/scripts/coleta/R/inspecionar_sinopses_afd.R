# Inspeciona a estrutura das Sinopses (2013-2021) e da AFD (2013-2021)
# Gera um arquivo pequeno de texto: estrutura_arquivos.txt
if (!requireNamespace("readxl", quietly = TRUE)) install.packages("readxl")
library(readxl)
setwd("CAMINHO/DA/PASTA")  # ajuste para a pasta com os arquivos do Inep

zips <- c("sinopse_estatistica_da_educacao_basica_2013.zip",
          "sinopse_estatistica_da_educacao_basica_2015.zip",
          "sinopse_estatistica_da_educacao_basica_2017.zip",
          "sinopse_estatistica_educacao_basica_2019.zip",
          "sinopses_estatisticas_censo_escolar_2021.zip",
          "adequacao_formacao_docente_municipios_2013.zip",
          "adequacao_formacao_docente_municipios_2015.zip",
          "AFD_2017_MUNICIPIOS.zip",
          "AFD_2019_MUNICIPIOS.zip",
          "AFD_2021_MUNICIPIOS.zip")

saida <- file("estrutura_arquivos.txt", open = "w", encoding = "UTF-8")
for (z in zips) {
  dest <- file.path("extraidos", sub("\\.zip$", "", z))
  dir.create(dest, recursive = TRUE, showWarnings = FALSE)
  # tar do Windows lida com nomes acentuados dentro do zip
  if (length(list.files(dest, recursive = TRUE)) == 0)
    system2("tar", c("-xf", shQuote(z), "-C", shQuote(dest)))
  xl <- list.files(dest, pattern = "\\.xlsx?$", recursive = TRUE, full.names = TRUE)
  xl <- xl[!grepl("^~", basename(xl))]          # ignora arquivos temporários do Excel
  writeLines(paste0("\n##### ", z), saida)
  for (f in xl) {
    writeLines(paste0("ARQUIVO: ", f), saida)
    sh <- excel_sheets(f)
    writeLines(paste0("ABAS: ", paste(sh, collapse = " | ")), saida)
    # para sinopse: mostra o cabeçalho das abas de Ensino Fundamental (1.1x)
    alvo <- if (grepl("sinopse", z)) sh[grepl("1\\.1[3-6]|Fundamental", sh)] else sh[1]
    for (s in head(alvo, 4)) {
      d <- suppressMessages(read_excel(f, sheet = s, col_names = FALSE, n_max = 12))
      writeLines(paste0("-- ABA ", s), saida)
      for (i in seq_len(nrow(d)))
        writeLines(paste(i, paste(substr(as.character(unlist(d[i, 1:min(20, ncol(d))])), 1, 40), collapse = " ; ")), saida)
    }
  }
}
close(saida)
cat("Pronto: estrutura_arquivos.txt\n")
