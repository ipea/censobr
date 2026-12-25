# Differences from the R package

The functions, arguments, defaults, help text, value labels and census years
come from the R code, through `helpers/export_from_r.R`.

## Functions without code

These functions exist in R but do not work in Python yet. Each one is listed
here with the reason, and leaves the list when its code is written. The tests
check both.

| Function | Reason |
|---|---|
| `censobr_cache` | in development |
| `data_dictionary` | in development |
| `get_censobr_cache_dir` | in development |
| `import_microdata22` | in development |
| `interview_manual` | in development |
| `questionnaire` | in development |
| `read_emigration` | in development |
| `read_families` | in development |
| `read_households` | in development |
| `read_mortality` | in development |
| `read_population` | in development |
| `read_tracts` | in development |
| `set_censobr_cache_dir` | in development |
