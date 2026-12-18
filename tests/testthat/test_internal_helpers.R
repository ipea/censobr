# Offline tests of internal helpers: no downloads, so they also run on CRAN

test_that("the 1960 warning has its own class and can be muffled", {
  testthat::expect_warning(
    warning_1960_microdata(),
    class = "censobr_warning_1960"
  )
  testthat::expect_no_warning(
    withCallingHandlers(
      warning_1960_microdata(),
      censobr_warning_1960 = function(w) invokeRestart("muffleWarning")
    )
  )
})

test_that("downloads identify censobr in the user agent", {
  ua <- censobr_user_agent()
  testthat::expect_match(ua, "^censobr/[0-9.]+ ")
  testthat::expect_match(ua, "github.com/ipea/censobr", fixed = TRUE)
})

test_that("the user agent can be changed with an option", {
  withr::local_options(censobr.useragent = "my-project (me@example.org)")
  testthat::expect_identical(censobr_user_agent(), "my-project (me@example.org)")

  withr::local_options(censobr.useragent = "")
  testthat::expect_error(censobr_user_agent())
})

test_that("download requests send the censobr user agent", {
  sent_ua <- NULL
  httr2::with_mocked_responses(
    function(req) {
      sent_ua <<- req$options$useragent
      httr2::response(status_code = 404L)
    },
    {
      withr::local_options(censobr.useragent = "censobr-test-agent")
      suppressMessages(
        download_file(
          file_url = "https://example.org/censobr_test_file.parquet",
          showProgress = FALSE,
          cache = FALSE,
          verbose = FALSE
        )
      )
    }
  )
  testthat::expect_identical(sent_ua, "censobr-test-agent")
})

test_that("cache_message() reports every cache state without error", {
  d <- withr::local_tempdir()
  absent <- file.path(d, "absent.parquet")
  present <- file.path(d, "present.parquet")
  writeLines("x", present)

  testthat::expect_message(
    cache_message(local_file = absent, cache = FALSE, verbose = TRUE),
    "Downloading data"
  )
  testthat::expect_message(
    cache_message(local_file = absent, cache = TRUE, verbose = TRUE),
    "storing it locally"
  )
  testthat::expect_message(
    cache_message(local_file = present, cache = TRUE, verbose = TRUE),
    "cached locally"
  )
  testthat::expect_message(
    cache_message(local_file = present, cache = FALSE, verbose = TRUE),
    "Overwriting"
  )
  testthat::expect_silent(
    cache_message(local_file = absent, cache = FALSE, verbose = FALSE)
  )
})

test_that("censobr_cache() returns the cached paths invisibly", {
  d <- withr::local_tempdir()
  withr::defer(set_censobr_cache_dir(path = NULL, verbose = FALSE))
  set_censobr_cache_dir(path = d, verbose = FALSE)

  # empty cache
  testthat::expect_invisible(censobr_cache(list_files = FALSE, verbose = FALSE))
  testthat::expect_identical(
    censobr_cache(list_files = FALSE, verbose = FALSE),
    character(0)
  )

  # one cached file, then deleted
  f <- file.path(d, "data_release_test", "2010_test.parquet")
  dir.create(dirname(f))
  writeLines("x", f)
  out <- testthat::expect_invisible(
    censobr_cache(list_files = FALSE, verbose = FALSE)
  )
  testthat::expect_length(out, 1)
  testthat::expect_identical(basename(out), "2010_test.parquet")

  out <- censobr_cache(list_files = FALSE, delete_file = "2010_test.parquet", verbose = FALSE)
  testthat::expect_length(out, 0)
})

test_that("censobr_cache(delete_file) matches exact file names only", {
  d <- withr::local_tempdir()
  withr::defer(set_censobr_cache_dir(path = NULL, verbose = FALSE))
  set_censobr_cache_dir(path = d, verbose = FALSE)

  rel <- file.path(d, "data_release_test")
  dir.create(rel)
  names <- c("2010_population_vX.parquet", "2010_households_vX.parquet",
             "2022_population.controlado_vX.parquet")
  for (n in names) writeLines("x", file.path(rel, n))

  # a partial name or a pattern deletes nothing, and says so
  testthat::expect_message(
    out <- censobr_cache(list_files = FALSE, delete_file = "2010"),
    "Not cached"
  )
  testthat::expect_length(out, 3)
  out <- censobr_cache(list_files = FALSE, delete_file = "population", verbose = FALSE)
  testthat::expect_length(out, 3)
  out <- censobr_cache(list_files = FALSE, delete_file = ".*", verbose = FALSE)
  testthat::expect_length(out, 3)

  # several exact names at once; names not cached are reported, not an error
  testthat::expect_message(
    out <- censobr_cache(
      list_files = FALSE,
      delete_file = c(names[1:2], "not_a_file.parquet")
    ),
    "not_a_file.parquet"
  )
  testthat::expect_identical(basename(out), names[3])

  # invalid input
  testthat::expect_error(censobr_cache(delete_file = NA_character_))
  testthat::expect_error(censobr_cache(delete_file = character(0)))
})
