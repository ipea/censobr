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
#'        keywords: `delete_file = "all"` deletes all of the cached files, and
#'        `delete_file = "old"` deletes only the files cached from previous data
#'        releases.
#' @template verbose
#'
#' @details
#' censobr caches data in a directory versioned by data release, so a new data
#' release does not read files downloaded from the previous one. Files from
#' previous releases are deleted automatically the first time data is downloaded
#' in a session, and can be deleted at any time with `delete_file = "old"`. Set
#' `options(censobr.keep_old_cache = TRUE)` to keep them, for example to go on
#' working with an older data release. Microdata imported with
#' `import_microdata22()` are never deleted automatically, because
#' censobr cannot download them again.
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
  # cache_dir <- glue::glue("{cache_dir}/data_release_{censobr_env$data_release}")

  # list cached files
  files <- list.files(cache_dir, recursive = TRUE, full.names = TRUE)

  # if (!fs::dir_exists(cache_dir)) return(character(0))

  if (length(files)==0) {
    if (isTRUE(verbose)) { cli::cli_alert_info("Cache directory is currently empty.") }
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
        unlink(to_delete, force = TRUE)
        if (isTRUE(verbose)) {
          removed <- basename(to_delete)
          cli::cli_alert_success("Removed {.file {removed}}.")
        }
      }

      if (length(not_cached) > 0 && isTRUE(verbose)) {
        cli::cli_alert_warning(
          "Not cached: {.file {not_cached}}. Use the exact file name, as listed by {.run censobr::censobr_cache()}."
        )
      }
    }

    # Delete ALL file
    if (identical(delete_file, 'all')) {

      # arrow memory-maps the Parquet files it has open, and Windows refuses to
      # remove a file that is still mapped. Collecting the datasets the user no
      # longer references releases those handles first.
      invisible(gc(verbose = FALSE))

      # delete any files from censobr, current and old data releases.
      # unlink() reports failure instead of throwing, which matters because a
      # file still open in the session is not an error the user can act on here
      unlink(cache_dir, recursive = TRUE, force = TRUE)

      locked <- list.files(cache_dir, recursive = TRUE, full.names = TRUE)

      if (length(locked) == 0) {
        if (isTRUE(verbose)) {
          cli::cli_alert_success("The following cache directory has been deleted: {cache_dir}")
          }
      } else {
        n <- length(locked)
        cli::cli_alert_warning(
          "{n} file{?s} could not be removed because {?it is/they are} still open in this R session. Restart R and run the function again to delete {?it/them}."
        )
      }
    }
  }

  # update list of cached files
  files <- list.files(cache_dir, recursive = TRUE, full.names = TRUE)

  # print file names
  if (isTRUE(list_files)) {

    if (isTRUE(verbose)) {
      cli::cli_alert_info("Files currently cached:")
      }

    # print files as a message
    if (isFALSE(print_tree)) {
      message(paste0(fs::path(files), collapse = '\n'))
    }

    # print dir as a tree
    if(isTRUE(print_tree) && dir.exists(cache_dir)){
      fs::dir_tree(cache_dir)
    }
  }

  return(invisible(files))
}


#' Delete files cached from previous data releases
#'
#' The cache directory is versioned by data release
#' (`{cache_dir}/data_release_{tag}`), so bumping the data release leaves the
#' files of the previous one behind. This deletes them.
#'
#' Only directories named `data_release_*` are considered, and the current
#' release is matched by equality rather than by pattern: the cache directory
#' can be any directory the user chose with [set_censobr_cache_dir()], so
#' anything else living there is none of the package's business.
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

  release_dirs <- list.files(
    cache_dir,
    pattern = "^data_release_",
    full.names = TRUE
  )
  release_dirs <- release_dirs[dir.exists(release_dirs)]

  current <- paste0("data_release_", censobr_env$data_release)
  old_dirs <- release_dirs[basename(release_dirs) != current]

  if (length(old_dirs) == 0) { return(invisible(character(0))) }

  old_files <- list.files(old_dirs, recursive = TRUE, full.names = TRUE)

  # controlled-access microdata cannot be downloaded again, so they are kept
  keep <- old_files[grepl("controlado", basename(old_files), fixed = TRUE)]
  drop <- setdiff(old_files, keep)

  freed <- sum(file.info(drop)$size, na.rm = TRUE)

  # arrow memory-maps the Parquet files it has open, and Windows refuses to
  # remove a file that is still mapped. Collecting the datasets the user no
  # longer references releases those handles first
  invisible(gc(verbose = FALSE))

  # unlink() reports failure instead of throwing, which matters because this
  # runs inside a read_*() call: a file still open in the session is not an
  # error the user can act on there
  unlink(drop, force = TRUE)

  deleted <- drop[!file.exists(drop)]
  locked <- drop[file.exists(drop)]

  # a directory that still holds controlled-access data is kept
  emptied <- old_dirs[vapply(
    old_dirs,
    function(d) length(list.files(d, recursive = TRUE)) == 0,
    logical(1)
  )]
  unlink(emptied, recursive = TRUE, force = TRUE)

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
