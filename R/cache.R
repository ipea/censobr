get_default_cache_dir <- function() { # nocov start
  fs::path(
    tools::R_user_dir("censobr", which = "cache")
  )
} # nocov end

get_config_cache_file <- function() { # nocov start
  fs::path(
    tools::R_user_dir("censobr", which = "config"),
    "cache_dir"
  )
} # nocov end

#' Set custom cache directory for censobr files
#'
#' Set custom directory for caching files from the censobr package. The user
#' only needs to run this function once. This set directory is persistent across
#' R sessions.
#'
#' If you import the 2022 controlled-access microdata with [import_microdata22()],
#' do not set the cache directory inside a cloud-synced or shared folder (e.g.
#' Dropbox, OneDrive, Google Drive or a network drive): IBGE's terms of use do not
#' allow these data to be kept where others can reach them.
#'
#' @param path String. The path to an existing directory. Use `path = NULL` to
#'        go back to the default directory.
#' @template verbose
#'
#' @return The path to the cache directory, invisibly. Called for its side
#'         effect of recording that path for future sessions.
#'
#' @export
#'
#' @family Cache data
#'
#' @examplesIf identical(tolower(Sys.getenv("NOT_CRAN")), "true")
#'
#' # keep the current setting, to restore it at the end
#' old_dir <- get_censobr_cache_dir()
#'
#' # Set custom cache directory
#' tempd <- tempdir()
#' set_censobr_cache_dir(path = tempd)
#'
#' # back to the default path
#' set_censobr_cache_dir(path = NULL)
#'
#' # restore the previous setting
#' set_censobr_cache_dir(path = old_dir)
#'
set_censobr_cache_dir <- function(path,
                                  verbose = TRUE) {

  checkmate::assert_string(path, null.ok = TRUE)
  checkmate::assert_logical(verbose, null.ok = FALSE)

  if (is.null(path)) {
    cache_dir <- get_default_cache_dir()
  } else {
    cache_dir <- fs::path_norm(path)
  }

  if (isTRUE(verbose)) {
    cli::cli_inform(
      c("i" = "censobr files will be cached at {.file {cache_dir}}."),
      class = "censobr_cache_dir"
    )
  }

  config_file <- get_config_cache_file()

  if (!fs::file_exists(config_file)) {
    fs::dir_create(fs::path_dir(config_file))
    fs::file_create(config_file)
  }

  cache_dir <- as.character(cache_dir)

  writeLines(cache_dir, con = config_file)

  return(invisible(cache_dir))
}

#' Get path to cache directory for censobr files
#'
#' Get the path to the cache directory currently being used for for the censobr
#' files
#'
#' @return Path to cache dir
#'
#' @export
#'
#' @family Cache data
#'
#' @examplesIf identical(tolower(Sys.getenv("NOT_CRAN")), "true")
#' # get path to cache directory
#' get_censobr_cache_dir()
#'
get_censobr_cache_dir <- function() {
  config_file <- get_config_cache_file()

  if (fs::file_exists(config_file)) {
    cache_dir <- readLines(config_file)
    cache_dir <- fs::path_norm(cache_dir)
  } else {
    cache_dir <- get_default_cache_dir()
  }

  cache_dir <- as.character(cache_dir)

  return(cache_dir)
}

#' Manage cached files from the censobr package
#'
#' @param list_files Logical. Whether to print a message with the address of all
#'        censobr data sets cached locally. Defaults to `TRUE`.
#' @param print_tree Logical. Whether the cache files should be printed in a
#'        tree-like format. This parameter only works if `list_files = TRUE`.
#'        Defaults to `FALSE`.
#' @param delete_file Character. The exact name of one or more cached files to
#'        delete, including the extension, e.g. `"2010_mortality_v1.0.0.parquet"`.
#'        Names are matched exactly, not as patterns, so a partial name deletes
#'        nothing. Run `censobr_cache()` to see the names of the cached files.
#'        Defaults to `NULL`, so that no file is deleted. Two values are read as
#'        keywords: `delete_file = "all"` deletes all files of censobr,
#'        including microdata imported with `import_microdata22()`, and
#'        `delete_file = "old"` deletes only the files cached from previous data
#'        releases.
#' @template verbose
#'
#' @details
#' censobr caches data in a directory versioned by data release, so a new data
#' release does not read files downloaded from the previous one. Files from
#' previous releases are deleted automatically after the first successful download
#' of a session, and can be deleted at any time with `delete_file = "old"`. Set
#' `options(censobr.keep_old_cache = TRUE)` to keep them, for example to go on
#' working with an older data release. Microdata imported with
#' `import_microdata22()` are never deleted automatically, because
#' censobr cannot download them again.
#'
#' Other files that you keep in the cache directory are not listed or deleted.
#' The exception are the folders named after a data release, such as
#' `data_release_v1.0.0`: they belong to censobr, which can delete any file in
#' them, so do not save your own files there. Older versions of censobr saved
#' files directly in the cache directory. These files are listed, and can be
#' deleted by name or with `delete_file = "all"`, but not with
#' `delete_file = "old"`.
#'
#' @return Invisibly, a character vector with the paths of the files still in
#'         the cache directory, after any deletion. It is empty if the cache is
#'         empty. Messages list the cached files and report what was deleted.
#' @export
#' @family Cache data
#' @examplesIf identical(tolower(Sys.getenv("NOT_CRAN")), "true")
#' # list all files cached
#' censobr_cache(list_files = TRUE)
#'
#' # delete a particular file, by its exact name
#' censobr_cache(delete_file = '2010_mortality_v1.0.0.parquet')
#'
censobr_cache <- function(list_files = TRUE,
                          print_tree = FALSE,
                          delete_file = NULL,
                          verbose = TRUE){

  # check inputs
  checkmate::assert_logical(list_files, any.missing = FALSE, len = 1)
  checkmate::assert_logical(print_tree, any.missing = FALSE, len = 1)
  checkmate::assert_character(delete_file, any.missing = FALSE, min.len = 1,
                              null.ok = TRUE)
  checkmate::assert_logical(verbose, null.ok = FALSE)

  if(isFALSE(list_files) && isTRUE(print_tree)) {
    cli::cli_abort("The parameter 'print_tree' can only be TRUE if list_files = TRUE")
  }

  cache_dir <- get_censobr_cache_dir()

  # list cached files, from all data releases
  files <- cache_files(cache_dir)

  if (length(files)==0) {
    if (isTRUE(verbose)) { cli::cli_alert_info("No censobr files are cached.") }
    return(invisible(character(0)))
  }

  # if wants to dele file
  # delete_file = "2_families.parquet"
  if (!is.null(delete_file)) {

    # "all" and "old" are keywords, not file names
    keyword <- identical(delete_file, "all") || identical(delete_file, "old")

    # Delete files cached from previous data releases
    if (identical(delete_file, 'old')) {
      delete_old_cache_dirs(verbose = verbose)
    }

    # delete files by their exact name. Names are not used as patterns, because
    # a pattern such as "2010" or "population" would delete far more files than
    # the user meant, including controlled-access microdata that cannot be
    # downloaded again
    if (isFALSE(keyword)) {
      to_delete <- files[basename(files) %in% delete_file]
      not_cached <- setdiff(delete_file, basename(files))

      if (length(to_delete) > 0) {
        locked <- delete_cache_files(to_delete)
        removed <- basename(setdiff(to_delete, locked))

        if (length(removed) > 0 && isTRUE(verbose)) {
          cli::cli_alert_success("Removed {.file {removed}}.")
        }
        alert_files_locked(locked)
      }

      if (length(not_cached) > 0 && isTRUE(verbose)) {
        cli::cli_alert_warning(
          "Not cached: {.file {not_cached}}. Use the exact file name, as listed by {.run censobr::censobr_cache()}."
        )
      }
    }

    # Delete ALL file
    if (identical(delete_file, 'all')) {

      # the files of the user in the cache directory are left alone, and so is
      # the directory itself
      locked <- delete_cache_files(files)
      delete_empty_dirs(cache_release_dirs(cache_dir))

      if (length(locked) == 0 && isTRUE(verbose)) {
        cli::cli_alert_success(
          "All censobr files in the following cache directory have been deleted: {cache_dir}"
        )
      }
      alert_files_locked(locked)
    }
  }

  # update list of cached files
  files <- cache_files(cache_dir)

  # print file names
  if (isTRUE(list_files)) {

    if (isTRUE(verbose)) {
      cli::cli_alert_info("Files currently cached:")
      }

    # print files as a message
    if (isFALSE(print_tree)) {
      message(paste0(fs::path(files), collapse = '\n'))
    }

    # print dirs as trees, followed by the files directly in the cache directory
    if(isTRUE(print_tree)){
      for (d in cache_release_dirs(cache_dir)) { fs::dir_tree(d) }
      loose <- files[dirname(files) == cache_dir]
      if (length(loose) > 0) { cat(loose, sep = '\n') }
    }
  }

  return(invisible(files))
}


#' Directories of data releases in the cache
#'
#' The cache directory can be any directory the user chose with
#' [set_censobr_cache_dir()], so only its subdirectories named exactly
#' `data_release_v<x.y.z>` are taken as belonging to censobr.
#'
#' @param cache_dir String. Path to the cache directory.
#'
#' @return Character. Paths to the directories.
#'
#' @keywords internal
cache_release_dirs <- function(cache_dir) {
  dirs <- list.files(
    cache_dir,
    pattern = "^data_release_v[0-9]+[.][0-9]+[.][0-9]+$",
    full.names = TRUE
  )
  dirs[dir.exists(dirs)]
}


#' Files of censobr in the cache
#'
#' Files in the directories of data releases, and files that older versions
#' saved directly in the cache directory. censobr v0.3.0 to v0.5.0 did so when
#' the user chose a directory, and v0.5.0 stored that choice permanently. Those
#' are recognised by their exact names, because the user can have other files in
#' the same place. No version after v0.5.0 does this, so the names below never
#' have to be updated.
#'
#' @param cache_dir String. Path to the cache directory.
#'
#' @return Character. Paths to the files.
#'
#' @keywords internal
cache_files <- function(cache_dir) {
  in_releases <- list.files(
    cache_release_dirs(cache_dir),
    recursive = TRUE,
    full.names = TRUE
  )

  microdata <- "population|households|families|mortality|emigration"
  tracts <- paste0(
    "Basico|Domicilio|DomicilioRenda|Entorno|ResponsavelRenda|Responsavel|",
    "PessoaRenda|Pessoa|Preliminares"
  )
  loose <- list.files(
    cache_dir,
    pattern = paste0(
      "^(1960|1970|1980|1991|2000|2010|2022)_(",
      # mortality was called "deaths" in v0.3.0
      "(", microdata, "|deaths|tracts_(", tracts, "))",
      "_v[0-9]+[.][0-9]+[.][0-9]+[.]parquet|",
      "dictionary_microdata_(", microdata, ")[.]html|",
      "dictionary_tracts[.]pdf|",
      "questionnaire_(long|short)[.]pdf|",
      "interview_manual[.]pdf)$"
    ),
    full.names = TRUE
  )
  loose <- loose[!dir.exists(loose)]

  c(in_releases, loose)
}


#' Delete files from the cache
#'
#' `unlink()` reports a failure instead of throwing, which matters because this
#' also runs inside a `read_*()` call: a file still open in the session is not
#' an error the user can act on there.
#'
#' @param files Character. Paths to the files.
#'
#' @return Character. The files that could not be deleted.
#'
#' @keywords internal
delete_cache_files <- function(files) {
  # arrow memory-maps the Parquet files it has open, and Windows refuses to
  # remove a file that is still mapped. Collecting the datasets the user no
  # longer references releases those handles first
  invisible(gc(verbose = FALSE))

  unlink(files, force = TRUE)
  files[file.exists(files)]
}


#' Delete directories that hold no files
#'
#' @param dirs Character. Paths to the directories.
#'
#' @return `NULL`, invisibly.
#'
#' @keywords internal
delete_empty_dirs <- function(dirs) {
  empty <- vapply(
    dirs,
    function(d) length(list.files(d, recursive = TRUE)) == 0,
    logical(1)
  )
  unlink(dirs[empty], recursive = TRUE, force = TRUE)
  invisible(NULL)
}


#' Report files that could not be deleted
#'
#' Shown also when `verbose = FALSE`, because the user asked for the deletion.
#'
#' @param locked Character. Paths to the files.
#'
#' @return `NULL`, invisibly.
#'
#' @keywords internal
alert_files_locked <- function(locked) {
  if (length(locked) > 0) {
    n <- length(locked)
    cli::cli_alert_warning(
      "{n} file{?s} could not be removed because {?it is/they are} still open in this R session: {.file {locked}}. Restart R and run the function again to delete {?it/them}."
    )
  }
  invisible(NULL)
}


#' Delete files cached from previous data releases
#'
#' The cache directory is versioned by data release
#' (`{cache_dir}/data_release_{tag}`), so bumping the data release leaves the
#' files of the previous one behind. This deletes them.
#'
#' Only directories named `data_release_v<x.y.z>` are considered: the cache
#' directory can be any directory the user chose with [set_censobr_cache_dir()],
#' so anything else living there is none of the package's business. Versions are
#' compared as numbers, and only those older than the current one are deleted. A
#' newer one can be there because another project uses a newer censobr.
#'
#' Microdata imported with `import_microdata22()` are never deleted.
#' They come from a zip file IBGE distributes under controlled access, so
#' censobr cannot download them again. A release directory that still holds
#' those files is kept.
#'
#' Set `options(censobr.keep_old_cache = TRUE)` to disable this entirely, for
#' example to keep working with an older data release.
#'
#' @template verbose
#'
#' @return The paths deleted, invisibly.
#'
#' @keywords internal
delete_old_cache_dirs <- function(verbose = TRUE) {

  # escape hatch for users pinning an older data release
  if (isTRUE(getOption("censobr.keep_old_cache", FALSE))) {
    return(invisible(character(0)))
  }

  cache_dir <- get_censobr_cache_dir()
  if (!dir.exists(cache_dir)) { return(invisible(character(0))) }

  release_dirs <- cache_release_dirs(cache_dir)
  release <- numeric_version(sub("^data_release_v", "", basename(release_dirs)))
  current <- numeric_version(sub("^v", "", censobr_env$data_release))
  old_dirs <- release_dirs[release < current]

  if (length(old_dirs) == 0) { return(invisible(character(0))) }

  old_files <- list.files(old_dirs, recursive = TRUE, full.names = TRUE)

  # controlled-access microdata cannot be downloaded again, so they are kept
  keep <- old_files[grepl("controlado", basename(old_files), fixed = TRUE)]
  drop <- setdiff(old_files, keep)

  freed <- sum(file.info(drop)$size, na.rm = TRUE)

  locked <- delete_cache_files(drop)
  deleted <- setdiff(drop, locked)

  # a directory that still holds controlled-access data is kept
  delete_empty_dirs(old_dirs)

  if (isTRUE(verbose)) {
    if (length(deleted) > 0) {
      n <- length(deleted)
      size <- format(structure(freed, class = "object_size"), units = "auto")
      releases <- basename(old_dirs)
      # qty() sets the quantity the plural after it agrees with, which would
      # otherwise be taken from `size`, the last value interpolated
      cli::cli_alert_success(
        "Deleted {n} file{?s} ({size}) cached from {cli::qty(length(releases))}{?a previous data release/previous data releases}: {.val {releases}}."
      )
    }

    if (length(keep) > 0) {
      k <- length(keep)
      cli::cli_alert_info(
        "Kept {k} file{?s} of controlled-access microdata, which cannot be downloaded again: {.file {keep}}."
      )
    }

    if (length(locked) > 0) {
      n <- length(locked)
      cli::cli_alert_warning(
        "{n} file{?s} from a previous data release could not be removed because {?it is/they are} still open in this R session. Restart R and run {.run censobr::censobr_cache(delete_file = 'old')} to delete {?it/them}."
      )
    }
  }

  return(invisible(deleted))
}


#' Delete files from previous data releases once per session
#'
#' Called after a download or an import has succeeded, never before: a failure
#' must not leave the user with neither the old files nor the new ones.
#'
#' Wraps [delete_old_cache_dirs()] so that the check runs only the first time a
#' versioned cache directory is resolved in a session. The cache directory
#' already checked is recorded, rather than a flag, so that a user who switches
#' directories with [set_censobr_cache_dir()] gets the new one checked too.
#'
#' @template verbose
#'
#' @return The paths deleted, invisibly.
#'
#' @keywords internal
prune_old_cache_once <- function(verbose = TRUE) {

  cache_dir <- get_censobr_cache_dir()

  if (identical(censobr_env$old_cache_checked, cache_dir)) {
    return(invisible(character(0)))
  }

  censobr_env$old_cache_checked <- cache_dir

  delete_old_cache_dirs(verbose = verbose)
}
