# Deleting files cached from previous data releases.
#
# These tests are offline: they build a fake cache directory and never download
# anything, so they also give coverage to code that is otherwise `nocov`.

testthat::skip_on_cran()

test_that("delete_old_cache_dirs removes previous releases only", {
  fake <- setup_fake_cache()
  use_fake_cache(fake)

  # a directory of the user's that censobr did not create must not be touched
  other_dir <- file.path(fake$cache_dir, "my_own_data")
  dir.create(other_dir)
  writeLines("mine", file.path(other_dir, "important.csv"))

  deleted <- delete_old_cache_dirs(verbose = FALSE)

  testthat::expect_length(deleted, 1)
  testthat::expect_false(dir.exists(fake$old_dir))
  testthat::expect_true(dir.exists(fake$new_dir))
  testthat::expect_true(
    file.exists(file.path(fake$new_dir, "1960_households_current.parquet"))
  )
  testthat::expect_true(file.exists(file.path(other_dir, "important.csv")))
})


test_that("delete_old_cache_dirs is a no-op when there is nothing to delete", {
  fake <- setup_fake_cache()
  use_fake_cache(fake)

  delete_old_cache_dirs(verbose = FALSE)

  testthat::expect_length(delete_old_cache_dirs(verbose = FALSE), 0)
  testthat::expect_true(dir.exists(fake$new_dir))
})


test_that("delete_old_cache_dirs reports what it deleted, and only if verbose", {
  fake <- setup_fake_cache()
  use_fake_cache(fake)

  testthat::expect_message(
    delete_old_cache_dirs(verbose = TRUE),
    "previous"
  )

  fake2 <- setup_fake_cache()
  use_fake_cache(fake2)

  testthat::expect_silent(delete_old_cache_dirs(verbose = FALSE))
  testthat::expect_false(dir.exists(fake2$old_dir))
})


test_that("controlled-access microdata are never deleted", {
  fake <- setup_fake_cache(files_old = c(
    "1960_households_v0.6.0.parquet",
    "2022_population.controlado_v0.6.0.parquet"
  ))
  use_fake_cache(fake)

  deleted <- delete_old_cache_dirs(verbose = FALSE)

  testthat::expect_length(deleted, 1)
  testthat::expect_true(dir.exists(fake$old_dir))
  testthat::expect_true(file.exists(
    file.path(fake$old_dir, "2022_population.controlado_v0.6.0.parquet")
  ))
  testthat::expect_false(file.exists(
    file.path(fake$old_dir, "1960_households_v0.6.0.parquet")
  ))
})


test_that("options(censobr.keep_old_cache = TRUE) disables the deletion", {
  fake <- setup_fake_cache()
  use_fake_cache(fake)

  withr::local_options(censobr.keep_old_cache = TRUE)

  testthat::expect_length(delete_old_cache_dirs(verbose = FALSE), 0)
  testthat::expect_true(dir.exists(fake$old_dir))
})


test_that("prune_old_cache_once runs once per cache dir", {
  fake <- setup_fake_cache()
  use_fake_cache(fake)

  testthat::expect_length(prune_old_cache_once(verbose = FALSE), 1)

  # a second old release appearing in the same session is not deleted again,
  # the check having already run for this cache dir
  dir.create(file.path(fake$cache_dir, "data_release_v0.5.0"))
  writeLines("old", file.path(fake$cache_dir, "data_release_v0.5.0", "x.parquet"))

  testthat::expect_length(prune_old_cache_once(verbose = FALSE), 0)
  testthat::expect_true(dir.exists(file.path(fake$cache_dir, "data_release_v0.5.0")))

  # but a different cache dir is checked
  fake2 <- setup_fake_cache()
  censobr::set_censobr_cache_dir(path = fake2$cache_dir, verbose = FALSE)

  testthat::expect_length(prune_old_cache_once(verbose = FALSE), 1)
  testthat::expect_false(dir.exists(fake2$old_dir))
})


test_that("censobr_cache(delete_file = 'old') deletes previous releases", {
  fake <- setup_fake_cache()
  use_fake_cache(fake)

  testthat::expect_message(
    censobr_cache(delete_file = "old", list_files = FALSE, verbose = TRUE),
    "previous"
  )

  testthat::expect_false(dir.exists(fake$old_dir))
  testthat::expect_true(dir.exists(fake$new_dir))
})


test_that("'old' is a keyword, not a file pattern", {
  # a cache path containing the word "old" must not be matched as a file
  fake <- setup_fake_cache(files_old = "1960_households_v0.6.0.parquet")
  use_fake_cache(fake)

  writeLines("keep", file.path(fake$new_dir, "old_looking_file.parquet"))

  censobr_cache(delete_file = "old", list_files = FALSE, verbose = FALSE)

  testthat::expect_true(
    file.exists(file.path(fake$new_dir, "old_looking_file.parquet"))
  )
})


# answers a download without using the network: writes `size` bytes, or fails
mock_download <- function(size = NULL, env = parent.frame()) {
  testthat::local_mocked_bindings(
    req_perform = function(req, path = NULL, ...) {
      if (is.null(size)) { stop("no connection") }
      writeBin(raw(size), path)
      httr2::response(200)
    },
    .package = "httr2",
    .env = env
  )
}

download <- function(cache = TRUE) {
  suppressMessages(download_file(
    file_url = "https://example.com/2010_mortality_new.parquet",
    showProgress = FALSE,
    cache = cache,
    verbose = FALSE
  ))
}


test_that("a failed download does not delete previous releases", {
  fake <- setup_fake_cache()
  use_fake_cache(fake)
  old_file <- file.path(fake$old_dir, "1960_households_v0.6.0.parquet")

  # no connection
  mock_download()
  testthat::expect_null(download())
  testthat::expect_true(file.exists(old_file))

  # incomplete file
  mock_download(size = 10)
  testthat::expect_null(download())
  testthat::expect_true(file.exists(old_file))

  # the next download of the same session works, and deletes them
  mock_download(size = 6000)
  testthat::expect_true(file.exists(download()))
  testthat::expect_false(dir.exists(fake$old_dir))
})


test_that("reading a cached file does not delete previous releases", {
  fake <- setup_fake_cache()
  use_fake_cache(fake)
  writeLines("new", file.path(fake$new_dir, "2010_mortality_new.parquet"))

  testthat::expect_true(file.exists(download()))
  testthat::expect_true(dir.exists(fake$old_dir))
})


test_that("import_microdata22 deletes previous releases only if it succeeds", {
  fake <- setup_fake_cache()
  use_fake_cache(fake)
  zip <- system.file(
    "extdata/microdata_2022_controlado_fake.zip",
    package = "censobr"
  )

  testthat::with_mocked_bindings(
    testthat::expect_error(import_microdata22(zip, verbose = FALSE), "disk full"),
    add_geography_cols = function(...) stop("disk full")
  )
  testthat::expect_true(dir.exists(fake$old_dir))

  import_microdata22(zip, verbose = FALSE)
  testthat::expect_false(dir.exists(fake$old_dir))
})
