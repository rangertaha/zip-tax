# Contributing

Bug reports and pull requests are welcome.

## Development

The project uses [uv](https://docs.astral.sh/uv/).

```sh
uv sync --all-extras
```

Run these before opening a pull request. The first five are what CI runs:

```sh
uv run ruff format --check ziptax tests
uv run ruff check ziptax tests
uv run mypy
uv run pytest
uv run sphinx-build -W -q -b html docs docs/_build/html
uv run pip-audit --skip-editable
```

## Pull requests

Keep a pull request to one change, add a test for any bug it fixes, and add a line under `## [Unreleased]` in `CHANGELOG.md` for anything a user would notice.

## Releasing

1. Move the `Unreleased` notes in `CHANGELOG.md` under the new version, and set `__version__` in `ziptax/__init__.py`.
2. Push a signed tag: `git tag -s v0.1.0 -m v0.1.0 && git push origin v0.1.0`.
3. Start the release: `gh workflow run release.yml --ref v0.1.0`.

The release workflow runs CI, publishes to PyPI, creates the GitHub release and deploys the docs. It needs, once:

* a PyPI trusted publisher for `zip-tax` (workflow `release.yml`, environment `pypi`)
* Pages set to deploy from GitHub Actions, with a `v*.*.*` tag rule on the `github-pages` environment
