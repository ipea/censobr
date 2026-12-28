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
  f <- file.path(d, "data_release_v1.0.0", "2010_test.parquet")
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

  rel <- file.path(d, "data_release_v1.0.0")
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


# Files that do not belong to censobr --------------------------------------

test_that("censobr_cache() does not list or delete the user's own files", {
  fake <- setup_fake_cache()
  use_fake_cache(fake)

  # the last one has the same name as a file of censobr, in another folder
  shared_name <- "1960_households_v0.6.0.parquet"
  mine <- file.path(
    fake$cache_dir,
    c("thesis.docx", "backup/notes.txt", paste0("backup/", shared_name),
      "backup/data_release_v0.6.0/x.parquet", "data_release_notes/x.txt")
  )
  for (f in mine) {
    dir.create(dirname(f), recursive = TRUE, showWarnings = FALSE)
    writeLines("mine", f)
  }

  listed <- censobr_cache(list_files = FALSE, verbose = FALSE)
  testthat::expect_setequal(
    basename(listed),
    c(shared_name, "1960_households_current.parquet")
  )

  censobr_cache(list_files = FALSE, delete_file = shared_name, verbose = FALSE)
  testthat::expect_false(file.exists(file.path(fake$old_dir, shared_name)))
  testthat::expect_true(all(file.exists(mine)))

  testthat::expect_message(
    left <- censobr_cache(list_files = FALSE, delete_file = "all"),
    "All censobr files"
  )
  testthat::expect_length(left, 0)
  testthat::expect_false(dir.exists(fake$new_dir))
  testthat::expect_true(all(file.exists(mine)))

  # only the user's files are left
  testthat::expect_message(censobr_cache(), "No censobr files are cached")
})

test_that("censobr_cache(delete_file = 'all') keeps the cache directory", {
  fake <- setup_fake_cache(files_old = "2022_population.controlado_v0.6.0.parquet")
  use_fake_cache(fake)

  testthat::expect_no_error(
    left <- censobr_cache(
      delete_file = "all",
      print_tree = TRUE,
      verbose = FALSE
    )
  )
  testthat::expect_length(left, 0)
  testthat::expect_true(dir.exists(fake$cache_dir))
  testthat::expect_length(list.files(fake$cache_dir), 0)
})

test_that("files that censobr 0.5.0 saved directly in the cache are recognised", {
  d <- withr::local_tempdir()
  use_fake_cache(list(cache_dir = d))

  from_censobr <- c(
    "2010_population_v0.3.0.parquet",
    "2010_deaths_v0.3.0.parquet",
    "2010_tracts_DomicilioRenda_v0.3.0.parquet",
    "2022_tracts_Preliminares_v0.3.0.parquet",
    "2010_dictionary_microdata_population.html",
    "1970_dictionary_tracts.pdf",
    "2000_questionnaire_short.pdf",
    "1960_interview_manual.pdf"
  )
  mine <- c(
    "2010_population_clean_v0.3.0.parquet",
    "2010_population_v0.3.0.parquet.bak",
    "my_2010_population_v0.3.0.parquet",
    "2015_population_v0.3.0.parquet",
    "2010_tracts_mine_v0.3.0.parquet",
    "2010_dictionary_notes.xlsx",
    "2010_questionnaire_translated.docx"
  )
  for (f in c(from_censobr, mine)) writeLines("x", file.path(d, f))

  testthat::expect_setequal(
    basename(censobr_cache(list_files = FALSE, verbose = FALSE)),
    from_censobr
  )

  # by name
  left <- censobr_cache(
    list_files = FALSE,
    delete_file = c(from_censobr[1], mine[1]),
    verbose = FALSE
  )
  testthat::expect_setequal(basename(left), from_censobr[-1])

  # all of them
  censobr_cache(list_files = FALSE, delete_file = "all", verbose = FALSE)
  testthat::expect_setequal(list.files(d), mine)
})

test_that("the cleanup deletes older data releases, and only those", {
  d <- withr::local_tempdir()
  use_fake_cache(list(cache_dir = d))
  withr::defer(censobr_env$data_release <- release)
  release <- censobr_env$data_release

  # as numbers, 1.10.0 is newer than 1.9.0. As text, it would be older
  censobr_env$data_release <- "v1.9.0"
  dirs <- paste0(
    "data_release_",
    c("v0.6.0", "v1.8.5", "v1.9.0", "v1.10.0", "v2.0.0", "test", "vX", "2")
  )
  for (f in dirs) {
    dir.create(file.path(d, f))
    writeLines("x", file.path(d, f, "2010_population.parquet"))
  }

  deleted <- delete_old_cache_dirs(verbose = FALSE)
  testthat::expect_length(deleted, 2)
  testthat::expect_setequal(list.files(d), dirs[-(1:2)])
})

test_that("a file that could not be deleted is reported, not called removed", {
  fake <- setup_fake_cache()
  use_fake_cache(fake)
  name <- "1960_households_v0.6.0.parquet"

  # imitates a file in use, on any system
  testthat::local_mocked_bindings(delete_cache_files = function(files) files)

  messages <- testthat::capture_messages(
    left <- censobr_cache(
      list_files = FALSE,
      delete_file = name,
      verbose = FALSE
    )
  )
  testthat::expect_match(messages, "could not be removed", all = FALSE)
  testthat::expect_false(any(grepl("Removed", messages)))
  testthat::expect_true(name %in% basename(left))
})

test_that("a file open in the session is not called removed (Windows)", {
  testthat::skip_on_os(c("mac", "linux", "solaris"))

  fake <- setup_fake_cache()
  use_fake_cache(fake)
  name <- "1960_households_v0.6.0.parquet"

  con <- file(file.path(fake$old_dir, name), open = "r")
  withr::defer(close(con))

  messages <- testthat::capture_messages(
    censobr_cache(list_files = FALSE, delete_file = name)
  )
  testthat::expect_match(messages, "could not be removed", all = FALSE)
  testthat::expect_false(any(grepl("Removed", messages)))
})
