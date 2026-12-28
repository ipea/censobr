# Made-up cache directories, shared by the tests of the cache functions.
#
# Nothing here is downloaded.

# builds a cache dir holding one current and one previous data release
setup_fake_cache <- function(files_old = "1960_households_v0.6.0.parquet") {
  cache_dir <- file.path(tempfile("censobr_cache"))

  old_dir <- file.path(cache_dir, "data_release_v0.6.0")
  new_dir <- file.path(
    cache_dir,
    paste0("data_release_", censobr_env$data_release)
  )

  dir.create(old_dir, recursive = TRUE)
  dir.create(new_dir, recursive = TRUE)

  for (f in files_old) {
    writeLines("old", file.path(old_dir, f))
  }
  writeLines("current", file.path(new_dir, "1960_households_current.parquet"))

  list(cache_dir = cache_dir, old_dir = old_dir, new_dir = new_dir)
}

# points censobr at a fake cache dir for the duration of the calling test, and
# resets the once-per-session guard
use_fake_cache <- function(fake, env = parent.frame()) {
  original <- get_censobr_cache_dir()
  censobr::set_censobr_cache_dir(path = fake$cache_dir, verbose = FALSE)
  censobr_env$old_cache_checked <- NULL

  withr::defer(
    {
      censobr::set_censobr_cache_dir(path = original, verbose = FALSE)
      censobr_env$old_cache_checked <- NULL
    },
    envir = env
  )
}
