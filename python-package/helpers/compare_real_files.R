# The R half of compare_real_files.py. It reads the same cache folder, and
# counts the columns listed by Python in python.csv.
args <- commandArgs(trailingOnly = TRUE)
folder <- args[2]
Sys.setenv(
  R_USER_CACHE_DIR = file.path(folder, "r-cache"),
  R_USER_CONFIG_DIR = file.path(folder, "r-config")
)
suppressMessages(pkgload::load_all(args[1], quiet = TRUE))
options(censobr.keep_old_cache = TRUE, warn = -1)
set_censobr_cache_dir(file.path(folder, "cache"), verbose = FALSE)

python <- utils::read.csv(
  file.path(folder, "python.csv"),
  header = FALSE, colClasses = "character", na.strings = character(),
  encoding = "UTF-8"
)
out <- list()
for (case in unique(python$V1)) {
  start <- Sys.time()
  part <- strsplit(case, "-", fixed = TRUE)[[1]]
  columns <- setdiff(unique(python$V2[python$V1 == case]), "")
  arguments <- list(
    year = as.numeric(part[2]), columns = columns, add_labels = "pt",
    verbose = FALSE
  )
  if (length(part) == 3) arguments$merge_households <- TRUE
  data <- suppressMessages(do.call(paste0("read_", part[1]), arguments))
  out[[length(out) + 1]] <- data.frame(case, "", "", format(nrow(data), scientific = FALSE)) |>
    stats::setNames(c("case", "column", "label", "n"))
  for (column in columns) {
    found <- data |>
      dplyr::select(label = dplyr::all_of(column)) |>
      dplyr::count(label) |>
      dplyr::collect()
    out[[length(out) + 1]] <- data.frame(
      case, column,
      label = ifelse(is.na(found$label), "NA", as.character(found$label)),
      n = format(found$n, scientific = FALSE, trim = TRUE)
    )
  }
  unlink(list.files(tempdir(), "^censobr_merged", full.names = TRUE))
  cat("R", case, round(difftime(Sys.time(), start, units = "secs")), "s\n")
}
out <- do.call(rbind, out)
con <- file(file.path(folder, "r.csv"), "w", encoding = "UTF-8")
utils::write.table(out, con, sep = ",", row.names = FALSE, col.names = FALSE, qmethod = "double")
close(con)
