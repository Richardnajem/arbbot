#!/usr/bin/env bash
# Pre-commit hook to ensure PLAN.MD is updated when other files change
python scripts/ensure-plan-updated.py || {
  echo "Pre-commit check failed: Please update PLAN.MD and stage it with your commit." >&2
  exit 1
}
exit 0