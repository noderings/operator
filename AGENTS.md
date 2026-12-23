# Agent instructions

Kopf-based Kubernetes operators (Proxmox, SolusVM, VirtFusion, Pterodactyl) in `src/`, their
Helm charts in `charts/`, tests in `tests/`. Python 3.12, Poetry.

## Commands

- Setup: `poetry config virtualenvs.in-project true && make poetry-install`
- Full check (run before finishing; changes no files): `make check`
  = `make lint` (Ruff check, Ruff format check, mypy, `helm lint --strict` on every chart)
  plus `make test` (pytest).
- Lint one file: `poetry run ruff check path/to/file.py`
- Type check: `poetry run mypy src`
- One test file: `poetry run pytest tests/test_config.py -q`
- Auto-fix and format: `make fmt`
- Lint one chart: `helm lint --strict charts/<name>`
- Git hook: `make hooks` makes pre-push run `make lint`.

There is no CI in this repository: `make check` is the gate.

## Rules

- Never silence a check (nolint, eslint-disable, noqa, type: ignore, `as any`,
  rubocop:disable) to get green. Fix the cause. A suppression needs the specific rule name
  and a reason.
- `[tool.ruff.lint.per-file-ignores]` and the mypy `disable_error_code` overrides in
  `pyproject.toml` are a baseline of old findings. Never add to them; when you fix a
  file's findings, delete its entry.
- Kopf runs handlers in registration order, which is the import order in
  `src/proxmox_operator/handlers.py` and `src/*/handlers/__init__.py`. Do not reorder
  those imports; the `# noqa: F401` imports there register handlers.
- Ruff is the only formatter (line length 100). Do not add Black or isort.
- No generated code. `requirements.txt` is exported from Poetry (`make poetry-export`) and
  is not tracked. After changing dependencies run `poetry lock --no-update`.
- `charts/*/charts/*.tgz` are vendored chart dependencies. After changing a `*-crds` chart,
  run `helm dependency update charts/<operator chart>` so the copy matches.
- Do not commit secrets, API tokens or registry credentials.
