# Warn that the 1960 microdata combine two IBGE releases

A warning, not a message, because it concerns the validity of the data,
so it is not silenced by `verbose = FALSE`. It has class
`censobr_warning_1960`, so users can muffle it specifically, e.g. with
`withCallingHandlers(..., censobr_warning_1960 = function(w) invokeRestart("muffleWarning"))`.

## Usage

``` r
warning_1960_microdata(call = rlang::caller_env())
```

## Arguments

- call:

  Environment used to attribute the warning to the `read_` function the
  user called, and not to this helper.

## Value

Called for its side effect of signalling a warning.
