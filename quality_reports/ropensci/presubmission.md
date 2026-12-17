# Pre-submission inquiry: draft

**Status:** DRAFT 2026-12-16, for the maintainer to review and post.
**Template:** `B-submit-a-presubmission-inquiry.md` from `ropensci/software-review` (fetched 2026-12-16).
**Where:** https://github.com/ropensci/software-review/issues/new/choose → "Submit a presubmission inquiry".
**When:** early January 2027, after the editors' pause (Dec 18 – Jan 4).
**Who posts:** the maintainer (@rafapereirabr).

## Before posting

- [ ] Merge `ropensci-software-review` into `main`. The bot and the editors look at the default
      branch, and several links below (`DESIGN.md`, `.github/CONTRIBUTING.md`, `.claude/`)
      exist only on the review branch today.
- [ ] pkgcheck green on `main`, or every remaining item explained (see `anticipated.md` §1).
- [ ] Re-paste the DESCRIPTION below from `main` if it changed after merging.
- [ ] Contributor ORCIDs: add any you have (Souza, Oliveira, Richardson, Svab). The bot flags
      them, but this is not a blocker.
- [ ] Keep a citable record of IBGE allowing the local Parquet conversion of controlled-access
      data (an IBGE e-mail or page), in case editors ask (`drafts-terms-ethics-ai.md`, question A).
- [ ] Read the whole text once more in your own voice. Everything between the two lines below
      is what you paste into the issue.

---

<!---
Below, please enter values for (1) submitting author GitHub handle (replacing "@github_handle"); and (2) Repository URL (replacing "https://repourl"). Values for additional package authors may also be specified, replacing "@github_handle1", "@github_handle2" - delete these if not needed. DO NOT DELETE HTML SYMBOLS (everything between "<!" and ">"). Replace only "@github_handle" and "https://repourl". This comment may be deleted once it has been read and understood.
--->

Submitting Author Name: Rafael H. M. Pereira
Submitting Author Github Handle: <!--author1-->@rafapereirabr<!--end-author1-->
Other Package Authors Github handles: (comma separated, delete if none) <!--author-others-->@antrologos<!--end-author-others-->
Repository:  <!--repourl-->https://github.com/ipea/censobr<!--end-repourl-->
Submission type: <!--submission-type-->Pre-submission<!--end-submission-type-->
Language: <!--language-->en<!--end-language-->

---

-   Paste the full DESCRIPTION file inside a code block below:

```
Type: Package
Package: censobr
Title: Download Data from Brazil's Population Census
Version: 1.0.0
Authors@R: 
    c(person(given="Rafael H. M.", family="Pereira", 
             email="rafa.pereira.br@gmail.com", 
             role=c("aut", "cre"), 
             comment = c(ORCID = "0000-0003-2125-7465")),
      person(given="Rogério J.", family="Barbosa", 
             email="antrologos@gmail.com", 
             role=c("aut"), 
             comment = c(ORCID = "0000-0002-6796-4547")),
      person(given="Pedro Herculano", family="Souza", 
             email="pedro.souza@ipea.gov.br", 
             role=c("ctb")),
      person(given="Diego Rabatone", family="Oliveira", 
             email="diraol@diraol.eng.br", 
             role=c("ctb")),
      person(given="Neal", family="Richardson", 
             email="neal.p.richardson@gmail.com", 
             role=c("ctb")),
      person(given="Haydee", family="Svab", 
             email="haydee.svab@gmail.com", 
             role=c("ctb")),
      person(given = "Ipea - Institute for Applied Economic Research",
             role = c("cph", "fnd"),
             comment = c(ROR = "02d3hy418")))
Description: Easy access to data from Brazil's population censuses. The package
             provides a simple and efficient way to download and read the data
             sets and the documentation of all the population censuses taken in
             and after 1960 in the country. The censuses are produced by the
             Brazilian Institute of Geography and Statistics (IBGE), Brazil's
             national statistical office, which publishes the original data
             files at <https://ftp.ibge.gov.br/Censos/>. The package is built on top of the 
             'Arrow' platform <https://arrow.apache.org/docs/r/>,  which allows 
             users to work with larger-than-memory census data using 'dplyr' 
             familiar functions. <https://arrow.apache.org/docs/r/articles/arrow.html#analyzing-arrow-data-with-dplyr>.
License: MIT + file LICENSE
URL: https://github.com/ipea/censobr, https://ipea.github.io/censobr/
BugReports: https://github.com/ipea/censobr/issues
Depends: 
    R (>= 4.4.0)
Imports:
    arrow (>= 15.0.1),
    checkmate,
    cli,
    dplyr,
    duckdb,
    fs,
    glue,
    httr2 (>= 1.0.0),
    rlang,
    tools
Suggests:
    covr,
    DBI,
    dbplyr,
    geobr (>= 2.0.1),
    ggplot2 (>= 3.3.1),
    rmarkdown,
    kableExtra,
    knitr,
    scales,
    testthat,
    withr
VignetteBuilder: 
    knitr
Encoding: UTF-8
Roxygen: list(markdown = TRUE)
Config/roxygen2/version: 8.1.0
Config/testthat/edition: 3
```


## Scope 

- Please indicate which category or categories from our [package fit policies](https://ropensci.github.io/dev_guide/policies.html#package-categories) or [statistical package categories](https://stats-devguide.ropensci.org/overview.html#overview-categories) this package falls under. (Please check one or more appropriate boxes below):

    **Data Lifecycle Packages**

	- [x] data retrieval
	- [ ] data extraction
	- [ ] data munging
	- [ ] data deposition
    - [ ] data validation and testing
	- [ ] workflow automation
	- [ ] version control
	- [ ] citation management and bibliometrics
	- [ ] scientific software wrappers
	- [ ] field and lab reproducibility tools
	- [ ] database software bindings
	- [ ] geospatial data
	- [ ] translation
    
     **Statistical Packages**

	- [ ] Bayesian and Monte Carlo Routines
	- [ ] Dimensionality Reduction, Clustering, and Unsupervised Learning
	- [ ] Machine Learning
	- [ ] Regression and Supervised Learning
	- [ ] Exploratory Data Analysis (EDA) and Summary Statistics
	- [ ] Spatial Analyses
	- [ ] Time Series Analyses
	- [ ] Probability Distributions


- Explain how and why the package falls under these categories (briefly, 1-2 sentences).  Please note any areas you are unsure of:

censobr retrieves the microdata, census-tract data and documentation (data dictionaries, questionnaires, interview manuals) of Brazil's population censuses from 1960 to 2022, produced by IBGE, Brazil's national statistical office. The data are harmonised across census years and returned as Arrow Datasets, so users can work with larger-than-memory data using dplyr. The data carry geography codes that join directly with the spatial data of {geobr}, but censobr itself does not handle spatial data, so we have not ticked "geospatial data".

- If submitting a statistical package, have you already [incorporated documentation of standards into your code via the **srr** package](https://stats-devguide.ropensci.org/pkgdev.html#pkgdev-srr)?

Not applicable: this is not a statistical package.

-   Who is the target audience and what are scientific applications of this package?  

Researchers, students and analysts in demography, economics, sociology, public health, urban studies and public policy who work with Brazilian census data. The census is the only source with full national coverage at fine geographic detail, so it is used to study population change, inequality, migration, housing, education, labour markets and mortality, often over several decades. Without censobr, each census comes in a different format, with different layouts and variable names, and the larger files do not fit in memory. censobr gives the same interface to every census since 1960. The package is on CRAN (version 1.0.0) and is described in a peer-reviewed article in *Dados* (Pereira & Barbosa, 2026, https://doi.org/10.1590/dados.2026.69.1.006).

-   Are there other R packages that accomplish the same thing? If so, how does yours differ or meet [our criteria for best-in-category](https://ropensci.github.io/dev_guide/policies.html#overlap)?

As far as we know, no other R package gives harmonised access to the census microdata and census-tract data of every Brazilian census since 1960. Related packages complement censobr:

- [{ibger}](https://docs.ropensci.org/ibger/) (rOpenSci) and [{sidrar}](https://CRAN.R-project.org/package=sidrar) retrieve aggregate tables from IBGE's SIDRA API, including published census tables. censobr gives the microdata and the tract-level data needed for custom tabulations, which SIDRA does not provide.
- [{PNADcIBGE}](https://CRAN.R-project.org/package=PNADcIBGE) and [{datazoom.social}](https://CRAN.R-project.org/package=datazoom.social) cover IBGE household surveys, not the census.
- [{basedosdados}](https://CRAN.R-project.org/package=basedosdados) is a client for a data lake on Google BigQuery and needs a Google Cloud account.
- [microdadosBrasil](https://github.com/lucasmation/microdadosBrasil) read several Brazilian microdata sets but is no longer maintained.
- [{geobr}](https://github.com/ipea/geobr), from the same team, provides the spatial data that censobr's geography codes join to.

- (If applicable) Does your package comply with our [guidance around _Ethics, Data Privacy and Human Subjects Research_](https://devguide.ropensci.org/policies.html#ethics-data-privacy-and-human-subjects-research)?

Yes. censobr gives access only to census data that IBGE has already released to the public: census-tract tables and sample microdata that IBGE de-identified before release (no names or addresses, coarse geography, and statistical disclosure control; for 2022 this includes subsampling, grouping of ages, local suppression and reweighting, as described in IBGE's *Notas metodológicas 03/2026*). We redistribute these data under Brazil's Open Data Policy (Decreto 8.777/2016), which allows reuse with credit to the source. The data files are prepared by an open pipeline in [ipea/censobr_prep_data](https://github.com/ipea/censobr_prep_data), whose README states the data terms of use. The package documentation and `citation("censobr")` ask users to cite IBGE as the source. censobr does not try to re-identify individuals or link the microdata to identifying sources.

For the 2022 census, IBGE releases the full sample microdata only under controlled access. censobr never downloads, hosts or redistributes these data. The function `import_microdata22()` reads only the files a user has obtained directly from IBGE, after signing IBGE's confidentiality agreement, and converts them into a local Parquet copy in the user's own cache (IBGE allows this conversion). The README and the vignette remind users of their obligations to IBGE: use the data only for the declared purpose, do not share them, do not keep them in cloud or shared folders, publish only aggregate results, and how to delete the local copy. censobr never deletes these files itself, because they cannot be downloaded again.

-  Any other questions or issues we should be aware of?:

1. **Repository location.** We would like censobr to stay in the `ipea` GitHub organisation, alongside {geobr} and our other packages, rather than be transferred to rOpenSci. We will adopt the rOpenSci Code of Conduct (already done in `.github/CODE_OF_CONDUCT.md`). Is that acceptable?
2. **Data hosted outside the package.** The data files are published as releases of a separate repository, [ipea/censobr_prep_data](https://github.com/ipea/censobr_prep_data) (MIT licence for the code, terms of use for the data in its README). The package pins one data release, and the cache is versioned by that release. Is the review scope the package only, or should we expect reviewers to look at the data pipeline as well?
3. **Test coverage in CRAN mode.** Almost all of the code acts on downloaded census files (42 files, about 6.5 GB, the largest 822 MB). Our tests run on the real data and are skipped on CRAN, so pkgcheck reports low coverage when it runs the tests in CRAN mode. With `NOT_CRAN=true` the same tests cover 99% of the code ([Codecov](https://app.codecov.io/gh/ipea/censobr)), and CI runs them on every push in a dedicated job. Download failures are tested offline with mocked responses. We would like to know whether this is acceptable, or whether you would expect offline fixtures.
4. **A package already on CRAN.** censobr has been on CRAN since 2023 and is at version 1.0.0. While preparing this inquiry we made some changes (contributing guide, code of conduct, safer tests, documentation of data provenance and ethics), all listed in NEWS.md. The API has not changed.

## Use of Generative AI

- [x] Generative AI tools were used to produce some of the material in this submission.

If so, please describe usage, and include links to any relevant aspects of your repository. See [our blog post](https://ropensci.org/blog/2026/02/26/ropensci-ai-policy/) for background. (Explicit advice is not yet included in our _Dev Guide_; we are hoping to update very soon, and ask your cooperation and transparency in the meantime.)

Since August 2026, the maintainers have used an AI coding assistant (Anthropic's Claude, through Claude Code) for parts of censobr's development. The instructions and configuration given to the assistant are public in the repository ([`CLAUDE.md`](https://github.com/ipea/censobr/blob/main/CLAUDE.md), [`MEMORY.md`](https://github.com/ipea/censobr/blob/main/MEMORY.md), [`.claude/`](https://github.com/ipea/censobr/tree/main/.claude)), and the reports of its work are in [`quality_reports/`](https://github.com/ipea/censobr/tree/main/quality_reports). We used it to:

- optimise a few internal functions and look for bugs;
- improve test coverage, by writing additional unit and regression tests;
- check the value labels of the `add_labels_*()` functions against IBGE's data dictionaries for every census year, and fix the mismatches it found. Each fix has a regression test, and the audit reports are in `quality_reports/`. The maintainer personally checked a sample of labels for several dozen variables against the IBGE dictionaries;
- prepare this submission (checklists and draft documentation);
- assist with the data-preparation pipeline in [ipea/censobr_prep_data](https://github.com/ipea/censobr_prep_data), whose assistant configuration is also public.

The package design, the API, the data pipeline and the data-release policy were designed by the human authors, and every AI-assisted change was reviewed by the maintainer before it was merged. [`DESIGN.md`](https://github.com/ipea/censobr/blob/main/DESIGN.md) explains the main design decisions, and [`CONTRIBUTING.md`](https://github.com/ipea/censobr/blob/main/.github/CONTRIBUTING.md) states our policy on AI-assisted contributions.

---

## Notes for the maintainer (not part of the post)

- **Category.** Only "data retrieval" is ticked, as planned. "geospatial data" would invite a spatial
  review the package does not need.
- **Questions to editors.** Items 1–3 are the ones most likely to change how the review is run;
  asking now avoids surprises in the full submission. Item 4 answers in advance the "recent churn"
  concern raised for another package (nomisdata, #733).
- **AI section.** Same facts as the confirmed statement in `drafts-terms-ethics-ai.md` §4 and in
  CONTRIBUTING.md. Keep them identical: a mismatch between the two is the first thing an editor
  would notice. Precedent: healthbR (#751) was put on hold over AI use, so transparency matters here.
- **"On CRAN since 2023":** verified, first CRAN release 0.1.0 on 2023-09-06.
- **The 2-year maintenance commitment** is asked in the full submission, not here.
