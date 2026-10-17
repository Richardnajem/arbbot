# Project Plan & Changelog

## Purpose
Document the high-level project plan, design decisions, and a concise changelog of notable changes. This file is the authoritative source for "what changed" and "what we're planning".

## How to use
- When you change code or documentation, **add a changelog entry** with date, author, short description, and affected files (if applicable).
- When you make a plan change (new milestones, tasks, or design notes), add or update the `Plan` section with clear next steps and owners.
- Keep entries short, actionable, and dated.

## Template for changelog entries
- YYYY-MM-DD (author) - Short summary. (files: list)

## Changelog
- 2026-02-19 - Added advanced arbitrage types: Triangular (3-leg arbitrage via CCXT), Funding Rate (long/short across exchanges), Flash Loan (DeFi smart contracts), CEX-DEX (centralized vs decentralized exchange arbitrage). Added UI tabs for each type with capital/risk indicators. (files: src/providers/triangular.py, funding_rate.py, flash_loan.py, cex_dex.py, src/app/ui/pages/*_page.py, src/models/opportunity.py)
- 2026-02-19 - Implemented ArbBot desktop UI: PySide6 app with Crypto/Stocks/Sports tabs, Settings/API Keys page, providers (crypto via CCXT, stocks via Yahoo/Stooq, sports demo), packaging to windowed exe, reliability helpers, CI fix. (files: src/app/, src/providers/, src/models/, src/ai/qwen_client.py, src/trading/orchestrator.py, etc.)
- 2026-02-19 - Added desktop arbitrage UI plan: PySide6 app, crypto/stocks/sports providers, API Keys page, packaging. (files: PLAN.MD)
- 2026-01-31 (richa) - Added enforcement scripts, CI workflow, and contributing guidance to require updates to `PLAN.MD`. (files: scripts/ensure-plan-updated.py, .github/workflows/plan-check.yml)

## Plan
- [x] Desktop UI: PySide6 main window with Crypto, Stocks, Sports tabs; shared opportunity table; status bar
- [x] Provider layer: base interface, CryptoArbProvider (wiring existing ArbitrageDetector), StocksArbProvider (free-first), SportsSurebetProvider (demo + key-based)
- [x] Advanced arbitrage types: Triangular, Funding Rate, Flash Loan, CEX-DEX providers and UI tabs
- [x] Settings/API Keys page: local key storage, provider enable/disable, runtime reload
- [x] Fix broken modules: add optional `qwen_client.py`, fix/remove `trading/orchestrator` import
- [x] Packaging: ArbBot.spec + build_exe.py targeting UI entrypoint, windowed exe, include config
- [x] Reliability: rate limiting, timeouts, retries; background workers; no UI freeze
- [x] CI: fix workflows to run lint/tests without mutating PLAN.MD
- [ ] Web3 integration: Add web3.py for CEX-DEX and Flash Loan execution (optional dependency)
- [ ] Smart contract templates: Provide Solidity templates for Flash Loan arbitrage

---

> Note: See `CONTRIBUTING.md` for guidelines on keeping `PLAN.MD` up to date and how to enable the local pre-commit hook.
