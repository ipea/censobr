# Keep the test suite away from the user's real censobr cache and settings.
#
# Several tests delete the whole cache (`censobr_cache(delete_file = "all")`)
# or reset the cache directory (`set_censobr_cache_dir(NULL)`). Run against the
# real cache, that would delete the user's downloads, including the 2022
# controlled-access files written by import_microdata22(), which cannot be
# downloaded again, and overwrite the user's chosen cache directory.
#
# tools::R_user_dir() honours R_USER_CACHE_DIR and R_USER_CONFIG_DIR, so
# pointing them at temporary directories makes get_censobr_cache_dir() and
# set_censobr_cache_dir() work inside the test sandbox only. Both are restored
# when the test run ends.
#
# Downloads then start from an empty cache on every run. To reuse downloads
# across local runs, set CENSOBR_TEST_CACHE to a directory used only for tests
# (the tests may empty it).

test_root <- withr::local_tempdir(
  pattern = "censobr-tests-",
  .local_envir = testthat::teardown_env()
)

withr::local_envvar(
  R_USER_CACHE_DIR = Sys.getenv(
    "CENSOBR_TEST_CACHE",
    unset = file.path(test_root, "cache")
  ),
  R_USER_CONFIG_DIR = file.path(test_root, "config"),
  .local_envir = testthat::teardown_env()
)
