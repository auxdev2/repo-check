# repo-check

Score a GitHub repository on the things people look for.

Repositories are judged in seconds: no description, no license, no tests, and
the visitor leaves. `repo-check` looks at a repository the way a stranger would
and tells you what is missing, with a score out of 100.

It uses only the Python standard library, so there is nothing to install beyond
Python itself.

## Example

```console
$ repo-check auxdev2/renpy-desktop
auxdev2/renpy-desktop  https://github.com/auxdev2/renpy-desktop

score: 60/100

  [pass] has a description        10/10
  [pass] has a README             20/20
  [pass] has a license            10/10
  [pass] has topics               10/10
  [fail] has tests                 0/15
         Add a few tests: they show the code is meant to work.
  [fail] runs CI                   0/15
         Add a GitHub Actions workflow so every push is checked.
  [fail] has a release             0/10
         Tag a version and publish a release when something works.
  [pass] pushed in the last year  10/10
```

## Install

```sh
pipx install git+https://github.com/auxdev2/repo-check
```

Or from a clone:

```sh
git clone https://github.com/auxdev2/repo-check
cd repo-check
pip install .
```

## Usage

```
repo-check [OPTIONS] REPOSITORY

ARGS:
    REPOSITORY    owner/name, or any github.com URL

OPTIONS:
    --json            print the report as JSON
    --token TOKEN     GitHub token, or set GITHUB_TOKEN
    --min-score N     exit with status 1 when the score is below N
    --version         print the version
```

Any of these forms work:

```sh
repo-check auxdev2/repo-check
repo-check https://github.com/auxdev2/repo-check
repo-check github.com/auxdev2/repo-check/tree/main
```

`--min-score` makes it usable in CI:

```sh
repo-check "$GITHUB_REPOSITORY" --min-score 80
```

## What it checks

| Check | Points | Why it matters |
| --- | --- | --- |
| has a description | 10 | it is the first thing people read |
| has a README | 20 | what it does, how to install it, how to use it |
| has a license | 10 | others need to know what they may do with the code |
| has topics | 10 | topics are how people find the project |
| has tests | 15 | tests show the code is meant to work |
| runs CI | 15 | every push gets checked, not just yours |
| has a release | 10 | a version people can download |
| pushed in the last year | 10 | an untouched repository looks abandoned |

## Notes

- Works without a token, but GitHub then allows 60 requests an hour. Pass
  `--token` or set `GITHUB_TOKEN` for more.
- Exit codes: `0` success, `1` below `--min-score`, `2` the check itself failed.

## License

MIT. See [LICENSE](LICENSE).
