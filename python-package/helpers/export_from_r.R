# Export what the Python package needs from the R package.
#
# The R code is the source. This script reads it and writes four files:
#
#   censobr/_api.py                  functions, arguments, defaults, help text
#   censobr/extdata/registry.json    data release, years, data sets, import types
#   censobr/extdata/labels.csv       value labels
#   tests/r_messages.json            text of the messages, warnings and errors
#
# From the root of the repository:
#
#   Rscript python-package/helpers/export_from_r.R           # write the files
#   Rscript python-package/helpers/export_from_r.R --check   # only compare
#
# What R cannot tell Python (types, wording that only fits R, examples) is in
# python_side.yml, next to this script. Needs the packages dplyr, jsonlite and
# yaml. It does not need arrow, and it does not load or install censobr.

suppressPackageStartupMessages(library(dplyr, warn.conflicts = FALSE))

args <- commandArgs(trailingOnly = FALSE)
script <- sub("^--file=", "", grep("^--file=", args, value = TRUE)[1])
only_check <- "--check" %in% args

helpers_dir <- dirname(normalizePath(script, winslash = "/"))
py_dir <- dirname(helpers_dir)

# folder of the R package. It moves to r-package/ after the rOpenSci review
r_dir <- dirname(py_dir)

fail <- function(...) {
  message("\nexport_from_r.R stopped: ", ...)
  quit(status = 1, save = "no")
}

read_utf8 <- function(path) {
  x <- readLines(path, encoding = "UTF-8", warn = FALSE)
  sub("\r$", "", x)
}

side <- yaml::read_yaml(file.path(helpers_dir, "python_side.yml"))


# 1. Load the R code ----------------------------------------------------------

# Only assignments are evaluated. `arrow` is replaced by a stub, because all we
# need from it are the names of the column types. `checkmate` only checks inputs
r_env <- new.env(parent = globalenv())
assign("::", function(pkg, name) {
  pkg <- as.character(substitute(pkg))
  name <- as.character(substitute(name))
  if (pkg == "arrow") {
    if (name == "schema") return(function(...) c(...))
    return(function() name)
  }
  if (pkg == "checkmate") return(function(...) invisible(TRUE))
  getExportedValue(pkg, name)
}, envir = r_env)

# method = "radix" sorts the same way in every language and system
r_files <- sort(list.files(file.path(r_dir, "R"), "\\.R$"), method = "radix")
r_code <- lapply(file.path(r_dir, "R", r_files), function(f) {
  as.list(parse(f, keep.source = FALSE, encoding = "UTF-8"))
})
names(r_code) <- r_files

is_assign <- function(x) is.call(x) && as.character(x[[1]])[1] %in% c("<-", "=")
for (code in r_code) for (x in code) if (is_assign(x)) eval(x, r_env)
r_env$.onLoad("", "")

# apply `f` to every call inside an expression
walk_calls <- function(x, f) {
  if (is.call(x)) f(x)
  if (is.call(x) || is.pairlist(x)) {
    for (i in seq_along(x)) {
      y <- x[[i]]
      if (!missing(y)) walk_calls(y, f)
    }
  }
}

# numbers, texts and `~ "label"` right-hand sides written in an expression
constants <- function(x) {
  num <- numeric(); chr <- character(); lab <- character()
  look <- function(x) {
    if (is.numeric(x)) num <<- c(num, x)
    if (is.character(x)) chr <<- c(chr, x)
    if (is.call(x) || is.pairlist(x)) {
      if (is.call(x) && identical(x[[1]], as.name("~")) && length(x) == 3) {
        rhs <- tryCatch(eval(x[[3]], baseenv()), error = function(e) NULL)
        if (is.character(rhs)) lab <<- c(lab, rhs)
      }
      for (i in seq_along(x)) {
        y <- x[[i]]
        if (!missing(y)) look(y)
      }
    }
  }
  look(x)
  list(num = num, chr = chr, lab = lab)
}


# 2. Labels -------------------------------------------------------------------

UNKNOWN <- 1999999999L
years_of <- r_env$.censobr_availability

label_functions <- grep("^add_labels_", ls(r_env), value = TRUE)
label_functions <- sort(label_functions, method = "radix")

# Run one add_labels_*() function on every code written in it, plus a code that
# is not in it and a missing value, and read the answers
run_labels <- function(fun, year, vars, codes) {
  probe <- c(as.integer(codes), UNKNOWN, NA_integer_)
  data <- as.data.frame(
    matrix(probe, length(probe), length(vars), dimnames = list(NULL, vars))
  )
  out <- fun(data, year = year, lang = "pt")

  rows <- lapply(vars, function(v) {
    z <- out[[v]]
    if (!is.character(z)) return(NULL)
    n <- length(z)
    if (!is.na(z[n])) {
      fail("`", v, "` (", year, ") gives a label to missing values.")
    }
    default <- z[n - 1L]
    known <- seq_len(n - 2L)
    # labels.csv cannot say "every other code, except these"
    if (!is.na(default) && anyNA(z[known])) {
      fail("`", v, "` (", year, ") labels codes that are not written in the R ",
           "code, but not all of them. Write each code, as in `x == 1 ~ \"label\"`.")
    }
    keep <- known[!is.na(z[known]) & (is.na(default) | z[known] != default)]
    rbind(
      data.frame(variable = rep(v, length(keep)),
                 code = sprintf("%d", probe[keep]),
                 label = z[keep]),
      if (!is.na(default)) data.frame(variable = v, code = "*", label = default)
    )
  })
  do.call(rbind, rows)
}

export_labels <- function() {
  all <- list()
  for (name in label_functions) {
    dataset <- sub("^add_labels_", "", name)
    fun <- r_env[[name]]
    found <- constants(body(fun))

    if (any(abs(found$num) >= UNKNOWN | found$num != floor(found$num))) {
      fail(name, "() uses a code that is not a whole number below ", UNKNOWN, ".")
    }
    codes <- sort(unique(found$num))
    vars <- unique(grep("^[A-Za-z][A-Za-z0-9_]{2,}$", found$chr, value = TRUE))
    vars <- vars[nchar(vars) <= 24]

    seen <- character()
    for (year in years_of[[dataset]]) {
      pairs <- run_labels(fun, year, vars, codes)

      # a condition such as `x > 5` would label codes that are not written in
      # the R code, and the export would miss them
      wider <- run_labels(fun, year, vars, sort(unique(c(0:3000, codes))))
      if (!identical(pairs, wider)) {
        fail(name, "() labels codes that are not written in its code (", year,
             "). Write each code, as in `x == 1 ~ \"label\"`.")
      }
      seen <- c(seen, pairs$label)
      all[[length(all) + 1]] <- cbind(dataset = dataset, year = year, pairs)
    }

    lost <- setdiff(unique(found$lab), seen)
    if (length(lost) > 0) {
      fail("some labels in ", name, "() never come out: ",
           paste(sQuote(lost, FALSE), collapse = ", "), ".")
    }
  }
  do.call(rbind, all)
}

labels <- export_labels()

to_csv <- function(d) {
  quote <- function(x) {
    x <- enc2utf8(as.character(x))
    q <- grepl('[",\n]', x)
    x[q] <- paste0('"', gsub('"', '""', x[q], fixed = TRUE), '"')
    x
  }
  c(paste(names(d), collapse = ","), do.call(paste, c(lapply(d, quote), sep = ",")))
}


# 3. Registry -----------------------------------------------------------------

# data sets of census tracts, written inside read_tracts()
tracts <- list()
walk_calls(body(r_env$read_tracts), function(x) {
  if (is_assign(x) && is.name(x[[2]]) &&
      grepl("^data_sets_[0-9]{4}$", as.character(x[[2]]))) {
    tracts[[sub("data_sets_", "", as.character(x[[2]]))]] <<- eval(x[[3]], baseenv())
  }
})
if (!setequal(names(tracts), as.character(years_of$tracts))) {
  fail("the years in read_tracts() differ from those in R/availability.R.")
}

# release that holds the documentation files, written in three functions
docs <- unlist(lapply(c("data_dictionary", "interview_manual", "questionnaire"),
  function(f) {
    urls <- grep("/releases/download/", constants(body(r_env[[f]]))$chr, value = TRUE)
    if (length(urls) == 0) fail(f, "() no longer has a download address.")
    urls
  }
))
if (length(unique(docs)) != 1) {
  fail("the documentation functions use different download addresses.")
}
address <- regmatches(docs[1], regexec("^(.*/releases/download/)([^/]+)/$", docs[1]))[[1]]

# tables in the zip file of IBGE, e.g. Domicilios = "households"
tables <- NULL
walk_calls(body(r_env$import_microdata22), function(x) {
  if (identical(x[[1]], as.name("switch")) && all(vapply(as.list(x)[-(1:2)], is.character, NA))) {
    tables <<- as.list(x)[-(1:2)]
  }
})
if (is.null(tables)) fail("the table names in import_microdata22() were not found.")

# Geography columns added to the imported tables. Each source column gets its
# own number, so the result says where every new column comes from
geography <- lapply(unlist(tables, use.names = FALSE), function(tbl) {
  schema <- r_env[[paste0("schema_", tbl)]]()
  prefix <- substr(names(schema)[1], 1, 1)
  source <- sprintf("%s00%d0", prefix, 1:9)
  d <- as.data.frame(as.list(stats::setNames(1001:1009, source)))
  out <- r_env$add_geography_cols(d, tbl)
  new <- setdiff(names(out), source)
  if (!identical(names(out)[seq_along(new)], new)) {
    fail("add_geography_cols() no longer puts the new columns first.")
  }
  # sub() drops the letter of the table: "D0010" becomes "0010"
  from <- vapply(new, function(v) {
    i <- match(out[[v]], unlist(d[1, ]))
    if (is.na(i)) "" else substring(source[i], 2)
  }, "")

  codes <- as.data.frame(matrix(0:99, 100, 9, dimnames = list(NULL, source)))
  z <- r_env$add_geography_cols(codes, tbl)
  names_of <- function(v) {
    i <- which(!is.na(z[[v]]))
    as.list(stats::setNames(z[[v]][i], i - 1L))
  }
  list(columns = as.list(from),
       abbrev_state = names_of("abbrev_state"),
       name_state = names_of("name_state"),
       name_region = names_of("name_region"))
})
if (length(unique(geography)) != 1) {
  fail("add_geography_cols() treats the tables of the 2022 census differently.")
}

registry <- list(
  data_release = r_env$censobr_env$data_release,
  docs_release = address[3],
  download_url = address[2],
  years = lapply(years_of, function(y) as.list(as.integer(y))),
  tracts_datasets = lapply(tracts, as.list),
  import_2022 = list(
    tables = tables,
    geography = geography[[1]],
    column_types = lapply(
      stats::setNames(nm = unlist(tables, use.names = FALSE)),
      function(tbl) as.list(r_env[[paste0("schema_", tbl)]]())
    )
  )
)

to_json <- function(x) {
  x <- jsonlite::toJSON(x, auto_unbox = TRUE, pretty = 2, null = "null")
  strsplit(enc2utf8(as.character(x)), "\n", fixed = TRUE)[[1]]
}


# 4. Messages -----------------------------------------------------------------

message_calls <- c("cli_abort", "cli_warn", "cli_inform", "cli_alert_info",
                   "cli_alert_success", "cli_alert_warning", "cli_alert_danger",
                   "message", "warning", "stop")

squish <- function(x) trimws(gsub("[[:space:]]+", " ", x))

export_messages <- function() {
  found <- list()
  for (file in names(r_code)) for (x in r_code[[file]]) {
    if (!is_assign(x) || !is.call(x[[3]]) ||
        !identical(x[[3]][[1]], as.name("function"))) next
    where <- as.character(x[[2]])

    # some texts are written in a variable first, e.g. `msg <- paste(...)`
    texts <- new.env(parent = baseenv())
    walk_calls(x[[3]], function(call) {
      if (is_assign(call) && is.name(call[[2]])) {
        value <- tryCatch(eval(call[[3]], baseenv()), error = function(e) NULL)
        if (is.character(value)) assign(as.character(call[[2]]), value, texts)
      }
    })

    walk_calls(x[[3]], function(call) {
      f <- call[[1]]
      name <- if (is.name(f)) as.character(f) else
        if (is.call(f) && identical(f[[1]], as.name("::"))) as.character(f[[3]]) else ""
      if (!name %in% message_calls) return()
      text <- tryCatch(eval(call[[2]], texts), error = function(e) NULL)
      entry <- list(file = file, "function" = where, call = name)
      if (is.character(text)) {
        entry$text <- as.list(squish(unname(text)))
      } else {
        # not a fixed text, such as the list of cached files
        entry$code <- squish(paste(deparse(call[[2]]), collapse = " "))
      }
      found[[length(found) + 1]] <<- entry
    })
  }
  found
}

messages <- export_messages()


# 5. Functions and help text --------------------------------------------------

WIDTH <- 84L

wrap <- function(text, first = "", rest = first) {
  words <- strsplit(text, " ", fixed = TRUE)[[1]]
  lines <- character(); line <- first; empty <- TRUE
  for (w in words) {
    if (!empty && nchar(line, "chars") + 1L + nchar(w, "chars") > WIDTH) {
      lines <- c(lines, line); line <- rest; empty <- TRUE
    }
    line <- paste0(line, if (empty) "" else " ", w)
    empty <- FALSE
  }
  c(lines, line)
}

# Help page to plain text. Paragraphs are separated by a blank line. "\001"
# marks an item of a list and "\002" a row of a table
rd_text <- function(x) {
  tag <- attr(x, "Rd_tag")
  if (is.null(tag)) tag <- "LIST"
  inside <- function(y = x) paste(vapply(y, rd_text, ""), collapse = "")
  switch(tag,
    TEXT = , RCODE = , VERB = paste(as.character(x), collapse = ""),
    COMMENT = , "\\dontshow" = "",
    "\\code" = , "\\verb" = {
      s <- inside()
      if (!nzchar(s)) "" else paste0("`", gsub("([A-Za-z_]) = ", "\\1=", s), "`")
    },
    "\\link" = , LIST = , "\\description" = , "\\details" = , "\\value" = , "\\title" = inside(),
    "\\emph" = paste0("*", inside(), "*"),
    # package names are written as \strong{{censobr}}
    "\\strong" = gsub("[{}]", "", inside()),
    "\\url" = inside(),
    "\\href" = paste0(rd_text(x[[2]]), " (", rd_text(x[[1]]), ")"),
    "\\itemize" = {
      s <- ""
      for (y in x) {
        s <- paste0(s, if (identical(attr(y, "Rd_tag"), "\\item")) "\n\n\001" else rd_text(y))
      }
      paste0(s, "\n\n")
    },
    "\\tabular" = {
      cells <- inside(x[[2]])
      rows <- trimws(strsplit(cells, "\003", fixed = TRUE)[[1]])
      paste0("\n\n", paste0("\002", rows[nzchar(rows)], collapse = "\n\n"), "\n\n")
    },
    "\\tab" = " | ",
    "\\cr" = "\003",
    "\\section" = inside(x[[2]]),
    fail("the help pages use ", tag, ", which this script cannot convert yet. ",
         "Add it to rd_text().")
  )
}

paragraphs <- function(x) {
  p <- strsplit(rd_text(x), "\n[ \t]*\n")[[1]]
  p <- squish(p)
  p <- gsub("\\bTRUE\\b", "True", p)
  p <- gsub("\\bFALSE\\b", "False", p)
  p <- gsub("\\bNULL\\b", "None", p)
  # c("a", "b") becomes ["a", "b"]
  p <- gsub("\\bc\\((\"[^)]*\")\\)", "[\\1]", p)
  p[nzchar(p)]
}

# Replace the wording that only fits R. Stops if the R text is gone, so that a
# change in R is not hidden by an old replacement
used <- integer()
python_words <- function(p, fun) {
  for (i in seq_along(side$replacements)) {
    r <- side$replacements[[i]]
    if (!is.null(r$only) && !fun %in% unlist(r$only)) next
    from <- squish(r$r)
    hit <- grepl(from, p, fixed = TRUE)
    if (any(hit)) used <<- union(used, i)
    p[hit] <- gsub(from, squish(r$python), p[hit], fixed = TRUE)
  }
  p[nzchar(p)]
}

format_block <- function(p, indent = "    ") {
  out <- character()
  for (i in seq_along(p)) {
    s <- p[i]
    item <- startsWith(s, "\001")
    row <- startsWith(s, "\002")
    # items and rows stay together, other paragraphs get a blank line
    if (i > 1 && !((item || row) && substr(p[i - 1], 1, 1) == substr(s, 1, 1))) {
      out <- c(out, "")
    }
    s <- if (item || row) trimws(substring(s, 2)) else s
    out <- c(out,
      if (item) wrap(s, paste0(indent, "- "), paste0(indent, "  "))
      else if (row) paste0(indent, "    ", s)
      else wrap(s, indent))
  }
  out
}

heading <- function(title) c("", paste0("    ", title), paste0("    ", strrep("-", nchar(title))))

py_default <- function(value, fun, arg) {
  if (is.null(value)) return("None")
  if (isTRUE(value)) return("True")
  if (identical(value, FALSE)) return("False")
  if (is.character(value) && length(value) == 1) return(jsonlite::toJSON(value, auto_unbox = TRUE))
  if (is.numeric(value) && length(value) == 1) return(format(value))
  fail("the default of `", arg, "` in ", fun, "() has no Python equivalent here. ",
       "Add it to py_default().")
}

# Some arguments have another name and default in Python
renamed_used <- character()
py_name <- function(arg) {
  new <- side$renamed[[arg]]
  if (is.null(new)) return(arg)
  renamed_used <<- union(renamed_used, arg)
  new$name
}

write_function <- function(fun) {
  page <- file.path(r_dir, "man", paste0(fun, ".Rd"))
  if (!is.function(r_env[[fun]]) || !file.exists(page)) {
    fail("NAMESPACE exports ", fun, "(), but it has no code in R/ or no help ",
         "page in man/. Run devtools::document().")
  }
  rd <- tools::parse_Rd(page, encoding = "UTF-8")
  tags <- vapply(rd, function(x) attr(x, "Rd_tag"), "")
  part <- function(tag) {
    x <- rd[tags == tag]
    if (length(x) == 0) return(character())
    python_words(paragraphs(x[[1]]), fun)
  }

  fm <- formals(r_env[[fun]])
  no_default <- vapply(fm, function(a) is.name(a) && !nzchar(as.character(a)), NA)

  py_names <- vapply(names(fm), py_name, "")
  default_of <- function(arg) {
    if (arg %in% names(side$renamed)) side$renamed[[arg]]$default
    else eval(fm[[arg]], baseenv())
  }

  type_of <- function(arg) {
    t <- side$types[[py_names[[arg]]]]
    if (is.null(t)) {
      fail("`", arg, "`, an argument of ", fun, "(), has no Python type. ",
           "Add it under `types` in python_side.yml.")
    }
    t
  }
  returns <- side$returns[[fun]]
  if (is.null(returns)) {
    fail(fun, "() has no Python return type. Add it under `returns` in python_side.yml.")
  }

  signature <- vapply(names(fm), function(a) {
    paste0("    ", py_names[[a]], ": ", type_of(a),
           if (!no_default[[a]]) paste0(" = ", py_default(default_of(a), fun, a)),
           ",")
  }, "")

  # arguments
  items <- Filter(function(x) identical(attr(x, "Rd_tag"), "\\item"),
                  unclass(rd[tags == "\\arguments"][1][[1]]))
  documented <- vapply(items, function(x) trimws(rd_text(x[[1]])), "")
  if (length(fm) > 0 && !setequal(documented, names(fm))) {
    fail("the arguments of ", fun, "() differ from its help page. Run devtools::document().")
  }
  arguments <- unlist(lapply(names(fm), function(a) {
    p <- paragraphs(items[[match(a, documented)]][[2]])
    p[1] <- sub("^(Numeric|String|Character|Logical|A logical)\\. +", "", p[1])
    c(paste0("    ", py_names[[a]], " : ", type_of(a)), format_block(python_words(p, fun), "        "))
  }))

  title <- part("\\title")
  description <- setdiff(part("\\description"), c(title, paste0(title, ".")))
  sections <- unlist(lapply(rd[tags == "\\section"], function(x) {
    c(heading(rd_text(x[[1]])), format_block(python_words(paragraphs(x), fun)))
  }))
  details <- part("\\details")

  examples <- side$examples[[fun]]
  if (is.null(examples)) {
    fail(fun, "() has no Python example. Add it under `examples` in python_side.yml.")
  }

  doc <- c(
    paste0('    r"""', title, "."),
    if (length(description)) c("", format_block(description)),
    if (length(arguments)) c(heading("Parameters"), arguments),
    heading("Returns"), format_block(c(paste0("`", returns, "`"), part("\\value"))),
    if (length(details)) c(heading("Notes"), format_block(details)),
    sections,
    heading("Examples"), paste0("    ", strsplit(trimws(examples), "\n", fixed = TRUE)[[1]]),
    '    """'
  )
  doc <- sub("[ ]+$", "", doc)

  # wording left over from R
  text <- setdiff(doc, paste0("    ", strsplit(trimws(examples), "\n", fixed = TRUE)[[1]]))
  left <- unlist(lapply(unlist(side$r_only_words), function(w) {
    hit <- grep(w, text, value = TRUE, perl = TRUE)
    if (length(hit)) paste0("  ", w, "  in: ", trimws(hit))
  }))
  if (length(left)) {
    fail("the help text of ", fun, "() has wording that only fits R. Add a ",
         "replacement in python_side.yml:\n", paste(left, collapse = "\n"))
  }

  # `year`, `dataset` and `type` get the error of censobr when left out. Others
  # keep the usual error of Python, as in R
  declared <- intersect(names(fm)[no_default], unlist(side$declared_by_user))
  c("", "",
    if (length(declared)) paste0("@declare(", paste0('"', declared, '"', collapse = ", "), ")"),
    if (length(fm)) c(paste0("def ", fun, "("), signature, paste0(") -> ", returns, ":"))
    else paste0("def ", fun, "() -> ", returns, ":"),
    doc,
    if (length(fm)) c(
      paste0("    return _impl.", fun, "("),
      paste0("        ", py_names, "=", py_names, ","),
      "    )"
    ) else paste0("    return _impl.", fun, "()"))
}

exported <- grep("^export\\(", read_utf8(file.path(r_dir, "NAMESPACE")), value = TRUE)
exported <- sort(sub("^export\\((.*)\\)$", "\\1", exported), method = "radix")

functions <- unlist(lapply(exported, write_function))

unused <- setdiff(seq_along(side$replacements), used)
if (length(unused) > 0) {
  fail("the R help pages no longer have this text, which python_side.yml replaces. ",
       "Update or delete the replacement:\n",
       paste0("  ", vapply(side$replacements[unused], function(r) squish(r$r), ""),
              collapse = "\n"))
}
gone <- setdiff(names(side$renamed), renamed_used)
if (length(gone)) {
  fail("python_side.yml has `renamed` for arguments that R does not have: ",
       paste(gone, collapse = ", "), ".")
}
for (part in c("returns", "examples")) {
  gone <- setdiff(names(side[[part]]), exported)
  if (length(gone)) {
    fail("python_side.yml has `", part, "` for functions that R does not export: ",
         paste(gone, collapse = ", "), ".")
  }
}

api <- c(
  '"""Public functions of censobr.',
  "",
  "Generated from the R package by helpers/export_from_r.R. Do not edit by hand:",
  "change the R code or helpers/python_side.yml, and run the script again.",
  '"""',
  "",
  "from __future__ import annotations",
  "",
  "from typing import TYPE_CHECKING",
  "",
  "from . import _impl",
  "from ._declare import declare",
  "",
  "if TYPE_CHECKING:",
  "    from pathlib import Path",
  "",
  "    import duckdb",
  "    import pandas",
  "    import polars",
  "    import pyarrow.dataset",
  "",
  "__all__ = [",
  paste0('    "', exported, '",'),
  "]",
  functions
)


# 6. Write or compare ---------------------------------------------------------

outputs <- list(
  "censobr/_api.py" = api,
  "censobr/extdata/registry.json" = to_json(registry),
  "censobr/extdata/labels.csv" = to_csv(labels),
  "tests/r_messages.json" = to_json(messages)
)

changed <- character()
for (name in names(outputs)) {
  new <- enc2utf8(unname(outputs[[name]]))
  path <- file.path(py_dir, name)
  old <- if (file.exists(path)) read_utf8(path) else character()
  if (identical(new, old)) next
  changed <- c(changed, name)

  if (only_check) {
    message("\n", name, " is out of date:")
    show <- function(sign, lines) {
      if (length(lines) == 0) return()
      message(paste0("  ", sign, " ", utils::head(lines, 8), collapse = "\n"))
      if (length(lines) > 8) message("  ", sign, " ... and ", length(lines) - 8, " more lines")
    }
    gone <- old[!old %in% new]
    added <- new[!new %in% old]
    show("-", gone)
    show("+", added)
    if (length(gone) + length(added) == 0) message("  the same lines in another order")
  } else {
    dir.create(dirname(path), recursive = TRUE, showWarnings = FALSE)
    writeBin(charToRaw(paste0(paste(new, collapse = "\n"), "\n")), path)
  }
}

pairs <- labels[labels$code != "*", ]
message(sprintf(
  "%d functions, %d dataset-years, %d labelled variables, %d code-label pairs, %d default labels, %d messages.",
  length(exported), nrow(unique(labels[c("dataset", "year")])),
  nrow(unique(labels[c("dataset", "year", "variable")])),
  nrow(pairs), sum(labels$code == "*"), length(messages)
))

if (length(changed) == 0) {
  message("The Python files match the R code.")
} else if (only_check) {
  message(
    "\nThe R code changed and the Python files did not. From the root of the ",
    "repository, run\n\n    Rscript python-package/helpers/export_from_r.R\n\n",
    "and commit the files it changes. You only need R, with the packages dplyr, ",
    "jsonlite and yaml."
  )
  quit(status = 1, save = "no")
} else {
  message("Updated: ", paste(changed, collapse = ", "))
}
