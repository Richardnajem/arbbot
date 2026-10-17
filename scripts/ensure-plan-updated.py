#!/usr/bin/env python3
"""Ensure PLAN.MD is present and updated when code or docs change.

Usage:
 - In CI: run as `python scripts/ensure-plan-updated.py` (the script detects GitHub environment variables and compares with the base ref).
 - In local pre-commit: it checks staged files and will require PLAN.MD to be staged if other files are changed.
"""
import os
import subprocess
import sys

PLAN_FILE = "PLAN.MD"


def run(cmd):
    return subprocess.check_output(cmd, text=True).splitlines()


def main():
    # Check PLAN.MD exists and is non-empty
    if not os.path.exists(PLAN_FILE):
        print(f"ERROR: {PLAN_FILE} is missing. Please add a plan/changelog entry.")
        return 2
    if os.path.getsize(PLAN_FILE) == 0:
        print(f"ERROR: {PLAN_FILE} is empty. Please add a plan/changelog entry.")
        return 2

    # Detect changed files
    changed = []
    github_base = os.environ.get("GITHUB_BASE_REF") or os.environ.get("GITHUB_REF_BASE")

    # If this isn't a git repo (e.g., local directory without .git), skip git-based checks.
    if not os.path.isdir(".git"):
        print("Warning: .git directory not found. Skipping git-based PLAN.MD enforcement. Ensure you update PLAN.MD manually.")
        return 0

    try:
        if github_base:
            # fetch base ref and compare
            print(f"Detected GitHub PR environment; comparing with origin/{github_base}...")
            subprocess.run(["git", "fetch", "origin", github_base], check=False)
            changed = run(["git", "diff", "--name-only", f"origin/{github_base}...HEAD"])
        else:
            # local pre-commit: staged files
            changed = run(["git", "diff", "--cached", "--name-only"])
    except subprocess.CalledProcessError:
        # fallback to porcelain status
        try:
            changed = run(["git", "status", "--porcelain"]) if changed == [] else changed
        except subprocess.CalledProcessError:
            print("Warning: git commands failed. Skipping git-based PLAN.MD enforcement.")
            return 0

    changed = [c.strip() for c in changed if c.strip()]

    if not changed:
        print("No changed files detected (nothing to check). OK.")
        return 0

    # Normalize paths
    norm_changed = [os.path.normpath(c) for c in changed]
    plan_changed = any(c == os.path.normpath(PLAN_FILE) for c in norm_changed)
    other_changes = [c for c in norm_changed if c != os.path.normpath(PLAN_FILE)]

    if other_changes and not plan_changed:
        print("ERROR: Changes were made to code or documentation but PLAN.MD does not include a corresponding update.")
        print("Changed files detected:")
        for f in other_changes[:100]:
            print(" - ", f)
        print("\nPlease add a changelog entry to PLAN.MD describing these changes and stage it for the commit/PR.")
        return 1

    print("PLAN.MD check passed.")
    return 0


if __name__ == "__main__":
    sys.exit(main())