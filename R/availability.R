# Single source of truth for which census years each public function serves.
# A new census release is added here, not in nine files. The help pages read
# these lists too (man/roxygen/templates/year.R), so run devtools::document()
# after changing them.
# Values transcribed verbatim from the literals they replace -- behaviour-preserving.
.censobr_availability <- list(
  population = c(1960, 1970, 1980, 1991, 2000, 2010, 2022),
  households = c(1960, 1970, 1980, 1991, 2000, 2010, 2022),
  families = c(2000, 2022),
  mortality = c(2010, 2022),
  emigration = c(2010),
  # years for which merge_households = TRUE is accepted. The household join
  # keys are chosen per year in merge_household_var(); 1980 and 1991 are
  # accepted but not merged, because their population microdata already carry
  # every household variable -- the function says so and returns the data
  merge_households = c(1960, 1970, 1980, 1991, 2000, 2010, 2022),
  tracts = c(2000, 2010, 2022),
  questionnaire = c(1960, 1970, 1980, 1991, 2000, 2010, 2022),
  interview_manual = c(1960, 1970, 1980, 1991, 2000, 2010, 2022),
  # `data_dictionary()` serves two dictionaries: the microdata one, a single
  # Excel file per census, and the census tract one. The per-data-set
  # dictionaries of the pre-2000 censuses were retired once the microdata
  # dictionary became available for every year.
  dictionary_microdata = c(1960, 1970, 1980, 1991, 2000, 2010, 2022),
  dictionary_tracts = c(1970, 1980, 1991, 2000, 2010, 2022)
)

# Internal accessor. Aborts loudly on an unregistered key: `data_dictionary()`
# builds its key at run time, and a silent NULL there would make `year %in% NULL`
# always FALSE and report an empty list of available years.
censobr_years <- function(key) {
  out <- .censobr_availability[[key]]
  if (is.null(out)) {
    cli::cli_abort("Internal error: no year list registered for {.val {key}}.")
  }
  out
}
