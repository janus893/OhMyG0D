# janus893/OhMyG0D/action -- KULANG charter lint

GitHub Action that lints `.ku` files against the RAZOR KU charter and optionally runs them.

## Usage

```yaml
name: KULANG charter
on: [push, pull_request]
jobs:
  charter:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: janus893/OhMyG0D/action@v0.1.0
        with:
          path: .
          run: 'true'        # also execute every .ku file
```

## Inputs

| name | default | description |
|---|---|---|
| `path` | `.` | Root to search for `.ku` files |
| `run` | `false` | If `true`, executes every `.ku` after linting |
| `python-version` | `3.12` | Python version |

## What it enforces

- **Charter rule #3** -- every `razor.cut(target)` must include a reason. The check fails on any `razor.cut(x)` with a single argument.
- **Charter rule #6** -- every `ritual.seal(r)` must include a proof. Same single-arg check.

Output uses GitHub annotations so violations show up inline in PRs.

`Noise is external. Action is kernel.`
