# Draft wording: AI use and the Python version

Status: DRAFT, 25 December 2026, for the maintainer to approve. Nothing here has been applied or posted.

These texts belong in two files that exist only on the `ropensci-software-review` branch (PR #93). They
should go in before PR #93 is merged, so that both branches carry them.

## 1. `.github/CONTRIBUTING.md`, "Use of generative AI"

Add as the last item of the list "The assistant was used to":

> - draft the plan and the code of a Python version of censobr, which is developed in the `python-package/`
>   folder of the `main` branch. It copies the functions and arguments of the R package, and its value labels,
>   census years and help text are generated from the R code.

The paragraph after the list stays as it is. It says that the maintainer reviewed every AI-assisted change
before it was merged, so it will also cover the Python code.

## 2. `quality_reports/ropensci/presubmission.md`

**Address of the repository.** Use the review branch, as rOpenSci's guide for authors asks when the
package is not reviewed on the default branch:

```
Repository:  <!--repourl-->https://github.com/ipea/censobr/tree/ropensci-software-review<!--end-repourl-->
```

**"Before posting", first item.** Replace it with:

> - [ ] Merge `ropensci-software-review` into `main`, and keep the branch. rOpenSci reviews the branch.

**Six links to files on `main`** (`CLAUDE.md`, `MEMORY.md`, `.claude`, `quality_reports`, `DESIGN.md`,
`CONTRIBUTING.md`). Change `/main/` to `/ropensci-software-review/`, so that editors see the files of the
version under review.

**"Any other questions or issues", item 4.** The last sentence, "The API has not changed", is no longer
right: `NEWS.md` on the same branch lists two breaking changes. Replace the sentence with:

> No function or argument was added, removed or renamed. Two things may affect existing users:
> `censobr_cache(delete_file = )` now matches exact file names instead of a pattern, to avoid deleting files
> by accident, and the package now requires R 4.4.0 or newer.

**"Any other questions or issues", new item 5:**

> 5. **A Python version in the same repository.** We are developing a Python version of censobr in a
>    `python-package/` folder on the `main` branch. It is not part of this submission. The review branch
>    contains only the R package, and we will change it only in response to the review or for urgent fixes.
>    After the review, we would like to move the R package from the root of the repository to an `r-package/`
>    folder, as in our sister packages {geobr} and {geocodebr}. Is that acceptable to you?

**"Use of Generative AI".** Add as the last item of the list, with the same text as in `CONTRIBUTING.md`:

> - draft the plan and the code of a Python version of censobr, which is developed in the `python-package/`
>   folder of the `main` branch. It copies the functions and arguments of the R package, and its value labels,
>   census years and help text are generated from the R code.

## Please check

- **The dates.** If the inquiry is posted before the `python-package/` folder exists on `main`, write "will
  be developed" in the three texts above.
- **If you accept the R fix for `delete_file = "all"`,** the text of item 4 needs one more sentence: "`"all"`
  now deletes only the data files of censobr, not everything else in the folder."
- `README.md` needs no change. Its paragraph on AI use is general and refers to `CONTRIBUTING.md`.
