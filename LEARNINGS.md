# Learning journal: building Sentinel

A daily record of what I learned while building Sentinel, an AI incident-response agent.
Writing things in my own words is how knowledge turns into mastery.

## How to write an entry

Each entry answers four questions:

1. **What I built**: the task and its commit(s).
2. **Concepts I learned**: explained simply, as if teaching a beginner.
3. **What went wrong and how I fixed it**: errors are the best teachers.
4. **In my own words**: one paragraph I write myself, without copying.

Commit this file with the work it describes, e.g. `docs(learnings): day 1 entry`.

---

## Day 1 (2026-12-03): Project setup, uv and Git

### What I built

- Created the `sentinel` project with `uv`, added dependencies, created the GitHub repository.
- First commit: `chore: scaffold project with uv, ruff, pytest`.

### Concepts I learned

**The terminal**

- The terminal runs commands in a _current folder_. `cd` changes it; most commands act on "here".
- `&&` runs the next command only if the previous one succeeded.

**uv and Python projects**

- `pyproject.toml` is the project's manifest: its name, Python version, dependencies and tool settings.
- `uv add <pkg>` writes the package into `pyproject.toml`, records exact versions in `uv.lock`, and installs it into `.venv/`.
- `uv.lock` pins exact versions so every machine installs the same thing (reproducibility). It is committed.
- `.venv/` is the project's private virtual environment. It is _not_ committed; anyone can rebuild it with `uv sync`.
- `--dev` dependencies (pytest, ruff, mypy) are needed to build and test, but are never shipped to production.
- The `src/` layout (`src/sentinel/`) keeps my package separate from tests and scripts, avoiding import mistakes.

**Git fundamentals**

- Three areas: working folder → staging area (`git add`) → history (`git commit`). `git push` uploads history to GitHub.
- A **branch** is a movable label pointing at a commit. My default branch was named `master`, but I pushed `main`.
- **Git does not track empty folders.** `apps/`, `benchmarks/`, `tests/` will appear on GitHub only once they contain a file.
- `.gitignore` lists files Git must never track: `.venv/`, caches, and above all `.env`, which will hold secrets such as API keys.

### What went wrong and how I fixed it

| Error                                        | Cause                                                                                                                                | Fix                                                                      |
| -------------------------------------------- | ------------------------------------------------------------------------------------------------------------------------------------ | ------------------------------------------------------------------------ |
| `nothing to commit, working tree clean`      | My earlier `git add` + `git commit` had already saved everything; there was nothing new.                                             | Not an error. `git log --oneline` showed the commit existed.             |
| `error: src refspec main does not match any` | I asked Git to push a branch called `main`, but my branch was called `master`. A _refspec_ names what to push; `main` named nothing. | `git branch -M main` renamed the branch, then `git push -u origin main`. |
| Config file named `.pre-commit-confit.yaml`  | A typo. Tools look for an exact filename, so a misspelled one is silently ignored.                                                   | Renamed to `.pre-commit-config.yaml`.                                    |
| `.env` was not in `.gitignore`               | Easy to forget, and dangerous: a pushed API key can be stolen within minutes by bots scanning GitHub.                                | Added `.env` and `.env.*` (but kept `.env.example`) to `.gitignore`.     |

### Commands I now understand

| Command              | Meaning                                              |
| -------------------- | ---------------------------------------------------- |
| `git status`         | What has changed, what is staged                     |
| `git log --oneline`  | Compact list of commits                              |
| `git branch`         | List branches; `*` marks the current one             |
| `git branch -M main` | Rename the current branch to `main` (`-M` forces it) |
| `git remote -v`      | Show where `origin` points on GitHub                 |
| `uv sync`            | Rebuild `.venv` exactly from `uv.lock`               |

### In my own words

The project structure was created using uv which is ultrafast python package and version manager written in rust. I revised the commands and refspec error knowledge was known. Got to know about mypy which a static type checker, ruff which is a formatter and pre-commit which runs ruff automatically before every commit.

### Questions for next time

- What exactly does a linter check that a formatter does not?
  -- linter analyses the code logic and look for potential bugs, bad practices and unsafe patterns where as formatter only looks on the page like for identation, spacing,etc. and doesnot alter behavior.
- Why do teams run checks both locally (pre-commit) _and_ in CI?
