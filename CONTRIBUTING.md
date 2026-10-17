# Contributing

## Keeping `PLAN.MD` up to date ✅

- When you make changes that affect behavior, design, or add/remove features, add a short changelog entry to `PLAN.MD`.
- Use the template: `YYYY-MM-DD (author) - Short summary. (files: list)`
- Update the `Plan` section if you add or change milestones or next steps.

## Local pre-commit hook

A sample pre-commit hook is provided in `.githooks/pre-commit.sh`. To enable it locally:

1. Run `git config core.hooksPath .githooks` (this sets the repo to use the `.githooks` folder for hooks).
2. Make the hook executable: `chmod +x .githooks/pre-commit.sh`.

The hook will call `scripts/ensure-plan-updated.py` and block commits that change code/docs without updating `PLAN.MD`.

## CI enforcement

Pull requests are validated by GitHub Actions via `.github/workflows/plan-check.yml`. PRs with code/docs changes must include a corresponding update to `PLAN.MD`.