# Drafts: data terms, ethics, and AI disclosure (for review)

**Status:** DRAFT 2026-12-15. Nothing is committed and nothing has been posted to any repo.

## Sources checked

The claims below were checked against the primary sources:

- **IBGE, *Notas metodológicas 03/2026 – Controle estatístico de confidencialidade dos microdados do CD2022***
  (https://ftp.ibge.gov.br/Censos/Censo_Demografico_2022/Microdados_e_Areas_de_Ponderacao/Documentacao/Notas%20metodol%c3%b3gicas/).
  I downloaded it and searched its text myself.
  - Section "Microdados de acesso controlado": the files are individually traceable.
  - Section "Fluxo de solicitação…": users must sign the *Termo de Compromisso de Confidencialidade e
    Responsabilidade* and accept a *Termo de Uso e Finalidade*. They also commit to:
    - not altering or modifying the content of the files;
    - not sharing or redistributing the files;
    - not storing them in the cloud or anywhere else third parties can reach;
    - not trying to identify, remove, modify or neutralise the traceability mechanisms.
- **Decreto 8.777/2016, arts. 2–4** (federal open-data policy): free use and redistribution, on
  condition of crediting the source. I relied on the research agent's reading for this one. Planalto
  pages load, but I did not re-open this one myself.
- **Not verified:** IBGE's general "Termos de uso" web page. ibge.gov.br blocks automated access.

---

## 1. `ipea/censobr_prep_data`: LICENSE (code)

Use the same format as censobr's own `LICENSE`, which works with `usethis::use_mit_license()`:

```
YEAR: 2026
COPYRIGHT HOLDER: censobr authors
```

In addition, a `LICENSE.md` with the full MIT text. Generate it with `usethis::use_mit_license("censobr authors")`.

## 2. `ipea/censobr_prep_data`: README section "Data licence and terms of use"

> **Data licence and terms of use.** The data files published in this repository's releases are
> modified versions (harmonised, recoded and converted to Parquet) of **public** data from the
> Brazilian Population Censuses. IBGE (Instituto Brasileiro de Geografia e Estatística) produces the
> censuses, and the original data remain its own. Brazil's federal Open Data Policy (Decreto
> nº 8.777/2016) allows data published by the federal government to be freely used, reused and
> redistributed, on condition that the source is credited. **Any use of these files must cite IBGE
> as the original source** (e.g. "Fonte: IBGE, Censo Demográfico [ano]") and should also cite
> censobr (`citation("censobr")`). The changes made here are documented in the pipeline code of
> this repository. They are not IBGE products, and results may differ slightly from IBGE's official
> tables; see the censobr NEWS for the data fixes in each release. This repository contains **only
> data IBGE has released publicly**. It does not and will not contain IBGE controlled-access
> ("acesso controlado") or restricted-access ("Sala de Acesso a Dados Restritos") microdata. Those
> come with terms that forbid redistribution. The MIT licence covers the code in this repository
> only, not IBGE's data.

## 3. Ethics statement (rOpenSci submission, and the README or vignette in D5)

> censobr gives access only to census data that IBGE has already released to the public. These are
> aggregate census-tract tables and sample microdata, which IBGE de-identified before release: no
> names or addresses, coarse geography, and statistical disclosure control (for 2022: subsampling,
> grouping of ages, local suppression and reweighting; IBGE, Notas metodológicas 03/2026). We
> redistribute these data under Brazil's Open Data Policy (Decreto 8.777/2016), crediting IBGE as
> the source, and document where our harmonised files differ from IBGE's own. censobr does not try
> to re-identify individuals or link microdata to identifying sources. Lei 5.534/1968 makes census
> responses confidential and for statistical use only.
>
> For the 2022 **controlled-access** microdata, censobr never downloads, hosts or redistributes any
> data. `import_microdata22()` reads only files that the user has obtained directly from IBGE after
> signing IBGE's *Termo de Compromisso de Confidencialidade e Responsabilidade*. The imported
> files stay on the user's machine, in their local cache. The documentation reminds users of their
> obligations to IBGE: use the data only for the declared purpose, do not share or redistribute
> them, do not keep them in cloud or shared storage, and publish only aggregate results.
> `import_microdata22()` converts the user's files into a local Parquet working copy for the user's
> own analysis, which IBGE's policy allows. The original zip from IBGE is never altered and remains the
> reference copy.

### Open question A: RESOLVED 2026-12-15

The maintainer confirms that IBGE policy allows converting controlled-access data into local Parquet files.
Keep a citable record of this (an IBGE e-mail or a page URL), because reviewers may ask for the source.

Original question, kept for the record:

IBGE's terms say the user must not modify the content of the delivered files, and must not
neutralise the traceability mechanisms. `import_microdata22()` writes a **new** Parquet copy of the
CSVs into the cache. The original zip is not touched, but the copy is a different format and
merges the per-state files.

- Whether this counts as "modifying" the files, and whether the traceability survives the copy, is
  a reading of IBGE's terms. **Neither I nor the package can settle that.**
- Recommended: ask IBGE (via the microdata contact channel) whether a local format conversion for
  personal analysis is compatible with the Termo de Compromisso. Until IBGE answers, document it
  honestly as "a local working copy for the user's own analysis; the original zip remains the
  reference copy".
- Independent of IBGE's answer, add to the docs of `import_microdata22()` and `set_censobr_cache_dir()`:
  - a warning that the cache directory must not be in a cloud-synced or shared folder (Dropbox,
    OneDrive, Google Drive, network shares) while it holds controlled-access data;
  - how to delete the data: by the exact names of the files, as the vignette `microdata_2022` shows.
  - New plan row **B8**.

---

## 4. "Use of generative AI" statement (CONTRIBUTING.md / README section in D6, and the submission form)

> **Use of generative AI.** Since August 2026, censobr's maintainers have used an AI coding assistant
> (Anthropic's Claude, via Claude Code) for parts of the package's development. The configuration
> and instructions given to the assistant are public in this repository: [`CLAUDE.md`](CLAUDE.md),
> [`MEMORY.md`](MEMORY.md) and [`.claude/`](.claude/). Reports from its work are in
> [`quality_reports/`](quality_reports/). The assistant was used to:
>
> - **optimise a few internal functions** and **look for bugs**;
> - **improve test coverage**, by writing additional unit and regression tests;
> - **check the value labels of `add_labels_*()` against IBGE's data dictionaries** for every census
>   year, and fix the mismatches it found. Each fix is covered by a regression test in
>   `tests/testthat/test_labels_*.R` (audit reports: `quality_reports/*label_audit*.md`);
> - adapt the labellers when categorical columns changed from text to integer codes in data release
>   v0.7.0;
> - prepare this rOpenSci submission (checklists and draft documentation).
> - assist with the data-preparation pipeline in [`ipea/censobr_prep_data`](https://github.com/ipea/censobr_prep_data), whose assistant configuration is also public in that repository.
>
> The package design, the API, the data pipeline and the data-release policy were designed by the
> human authors. Every AI-assisted change was reviewed by the maintainer before it was merged. For
> the value labels in particular, the maintainer personally checked a sample of labels for several
> dozen variables against the IBGE data dictionaries.

**Confirmed by the maintainer (2026-12-15):** use since August 2026; API, pipeline and data-release policy designed by the human authors; every AI-assisted change reviewed before merging; AI also used in `censobr_prep_data`.
