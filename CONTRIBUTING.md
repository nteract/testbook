# So You Want to Contribute to testbook!

We welcome all contributions to testbook both large and small. We encourage you to join our community.

## Our Community Values

We are an open and friendly community. Everybody is welcome.

We encourage friendly discussions and respect for all. There are no exceptions.

All contributions are equally important. Documentation, answering questions, and fixing bugs are equally as valuable as adding new features.

Please read our entire code of conduct [here](https://github.com/nteract/nteract/blob/master/CODE_OF_CONDUCT.md). Also, check out the for the [Python](https://github.com/nteract/nteract/blob/master/CODE_OF_CONDUCT.md) code of conduct.

## Setting up Your Development Environment

Following these instructions should give you an efficient path to opening your first pull-request.

### Cloning the testbook Repository

Fork the repository to your local Github account. Clone this repository to your local development machine.

```bash
git clone https://github.com/<your_account>/testbook
cd testbook
```

### Set Up the Environment

testbook uses [uv](https://docs.astral.sh/uv/) to manage its development environment. [Install uv](https://docs.astral.sh/uv/getting-started/installation/), then run from the repository root:

```bash
uv sync
uv run pre-commit install
```

`uv sync` creates `.venv/`, installs testbook in editable mode along with the `dev` dependency group (test and lint tools, including an IPython kernel), and pins everything to `uv.lock`. `pre-commit install` runs ruff, mypy and some file checks on each commit.

### Running Tests Locally

If you are contributing documentation, jump to [Building Documentation](#building-documentation).

```bash
uv run pytest
```

To run against a specific Python version (uv downloads it if needed):

```bash
uv run --python 3.13 pytest
```

CI tests Python 3.10 through 3.15.

### Linting, Formatting and Type Checking

```bash
uv run pre-commit run --all-files
```

Or run the tools one at a time: `uv run ruff check --fix`, `uv run ruff format` and `uv run mypy`.

### Building Documentation

The documentation is built with [Sphinx](https://www.sphinx-doc.org/) and [MyST](https://myst-parser.readthedocs.io/), so pages in `docs/` are written in Markdown. To build the HTML:

```bash
uv run --group docs sphinx-build -b html docs docs/_build/html
```

Then open `docs/_build/html/index.html`.

### Updating Dependencies

Change dependencies with `uv add` / `uv remove` (add `--group <name>` for development tools), or edit `pyproject.toml` and run `uv lock`. Commit `uv.lock` together with `pyproject.toml`. To upgrade every locked version, run `uv lock --upgrade`.

## So You're Ready to Pull Request

The general workflow for this will be:

1. Run the tests and pre-commit checks locally
2. Push changes to your forked repository
3. Open a pull request to the main repository

### Push Changes to Forked Repo

Your commits should be pushed to the forked repository. To verify this type

```bash
git remote -v
```

and ensure the remotes point to your GitHub. Don't work on the master branch!

1. Commit changes to local repository:
   ```bash
   git checkout -b my-feature
   git add <updated_files>
   git commit
   ```
2. Push changes to your remote repository:
   ```bash
   git push -u origin my-feature
   ```

### Create Pull Request

Follow [these](https://help.github.com/articles/creating-a-pull-request-from-a-fork/) instrucutions to create a pull request from a forked repository. If you are submitting a bug-fix for a specific issue make sure to reference the issue in the pull request.

There are good references to the [Git documentation](https://git-scm.com/doc) and [Git workflows](https://docs.scipy.org/doc/numpy/dev/gitwash/development_workflow.html) for more information if any of this is unfamiliar.

_Note: You might want to set a reference to the main repository to fetch/merge from there instead of your forked repository. You can do that using:_

```bash
git remote add upstream https://github.com/nteract/testbook
```

It's possible you will have conflicts between your repository and master. Here, `master` is meant to be synchronized with the `upstream` repository. GitHub has some good [documentation](https://help.github.com/articles/resolving-a-merge-conflict-using-the-command-line/) on merging pull requests from the command line.

Happy hacking on testbook!
