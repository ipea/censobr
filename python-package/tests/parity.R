# Runs calls to the R package for test_parity.py.
#   Rscript parity.R <folder of the R package> <calls.json> <output folder>
args <- commandArgs(trailingOnly = TRUE)
suppressMessages(suppressWarnings(pkgload::load_all(args[1], quiet = TRUE)))
options(cli.width = 10000, cli.num_colors = 1L, cli.unicode = TRUE)

flat <- function(x) trimws(gsub("[[:space:]]+", " ", enc2utf8(cli::ansi_strip(x))))
text <- function(cnd) flat(rlang::cnd_message(cnd))

calls <- jsonlite::read_json(args[2], simplifyVector = FALSE)
answers <- lapply(calls, function(call) {
  options(censobr.keep_old_cache = TRUE)
  set_censobr_cache_dir(call$cache, verbose = FALSE)
  arguments <- lapply(call$args, function(x) if (is.list(x)) unlist(x) else x)
  messages <- warnings <- character()
  answer <- list(id = call$id)
  value <- tryCatch(
    withCallingHandlers(
      do.call(call$fun, arguments),
      message = function(m) { messages <<- c(messages, text(m)); invokeRestart("muffleMessage") },
      warning = function(w) { warnings <<- c(warnings, text(w)); invokeRestart("muffleWarning") }
    ),
    error = function(e) { answer$error <<- text(e); NULL }
  )
  if (is.character(value)) {
    answer$path <- value
  } else if (!is.null(value)) {
    # not collect(), which turns small int64 values into int32
    if (!is.data.frame(value)) value <- dplyr::compute(value)
    arrow::write_parquet(value, file.path(args[3], paste0(call$id, ".parquet")))
  }
  answer$messages <- as.list(messages)
  answer$warnings <- as.list(warnings)
  answer
})
con <- file(file.path(args[3], "answers.json"), "w", encoding = "UTF-8")
writeLines(jsonlite::toJSON(answers, auto_unbox = TRUE), con)
close(con)
