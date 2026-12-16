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
