# AGENTS.md — ArbBot (arbitrage scanner)

> **AI/human orientation.** What this is and **which file to edit**. Quick start
> is [`QUICK_START.md`](./QUICK_START.md); roadmap [`PLAN.MD`](./PLAN.MD); tests
> [`TEST_PLAN.md`](./TEST_PLAN.md).

## What this is

A desktop (PySide6) scanner that looks for **arbitrage opportunities** across three
domains, each shown on its own tab:

- **Crypto** — cross-exchange price gaps (Binance, Kraken, Coinbase via `ccxt`).
- **Stocks** — price discrepancies across free data sources (Yahoo, Stooq),
  explicitly labelled **"indicative (delayed)"**.
- **Sports betting** — surebet opportunities; **demo mode by default**.

**Stack:** Python · PySide6 (Qt) · `ccxt` · pandas/numpy · requests · PyYAML ·
optional local AI (LM Studio/Qwen-compatible).

## Layout

| Path | What it is |
|---|---|
| `run.py` | Launch the desktop app |
| `src/app/main.py` | App entry (`python -m src.app.main`) |
| `src/app/ui/` | Qt UI — `main_window.py`, dialogs, `opportunity_table.py`, `pages/`, `theme.py` |
| `src/arbitrage/detector.py` | Core opportunity detection |
| `src/arbitrage/ai_analyzer.py` | Optional AI scoring/analysis |
| `src/providers/` | One provider per data source/strategy — `crypto.py`, `stocks.py`, `sports.py`, `triangular.py`, `funding_rate.py`, `flash_loan.py`, `cex_dex.py`, `all_opportunities.py`, … |
| `src/providers/base.py` | Provider interface every source implements |
| `src/trading/orchestrator.py` | Execution orchestration; executors in `src/trading/executors/` |
| `src/marketdata/`, `src/models/`, `src/integrations/`, `src/ai/`, `src/utils/` | Support modules |
| `config/config.yaml`, `config/exchanges.yaml` | App + exchange configuration |
| `scripts/build_exe.py` | PyInstaller build → `dist/ArbBot.exe` |
| `tests/` | Pytest suite |

## Where to edit

| I want to change… | Edit |
|---|---|
| Add/repair a data source or strategy | `src/providers/<name>.py` (implement `base.py`), register in `all_opportunities.py` |
| How opportunities are detected/ranked | `src/arbitrage/detector.py` |
| A screen/tab or dialog | `src/app/ui/` |
| Execution behaviour | `src/trading/orchestrator.py`, `src/trading/executors/` |
| Exchanges / API keys / thresholds | `config/exchanges.yaml`, `config/config.yaml` |
| AI analysis | `src/arbitrage/ai_analyzer.py`, `src/ai/` |
| Packaging | `ArbBot.spec`, `scripts/build_exe.py` |

## Run it

```bash
# Isolated environment (created for this repo):
.venv/Scripts/python.exe run.py

# Tests:
.venv/Scripts/python.exe -m pytest tests -v
```

## Error logging

Providers and the detector use Python `logging`. When a source fails, it must be
reported (the UI has an **errors dialog** — `src/app/ui/errors_dialog.py`) rather
than silently returning no opportunities.

## Data-honesty rules

- Stocks are **delayed/indicative** — keep that label (`QUICK_START.md`).
- Sports betting defaults to **demo mode**; anything simulated must be visibly
  labelled as such and never mixed with live feeds.
- A provider that cannot reach its source reports the failure — never a fabricated
  or zero-filled opportunity list.

## Gotchas

- `PySide6` is required for the UI; headless tests import Qt, so run them under the
  venv that has the requirements installed.
- API keys are stored locally in `.arbbot_secrets.json` (via the Settings dialog),
  not in the repo.
- Free market-data sources rate-limit; provider code is expected to back off and
  surface throttling (see the retry helpers in `src/utils/`).

## Release rule (mandatory)

`release.bat` in this folder runs these steps for you (`--help` lists the flags: `--yes`, `--build-only`, `--no-deploy`, `--check`).

Version lives in `src/__init__.py` (`__version__`); there is no `package.json`.

1. **Version** - bump `__version__`.
2. **Verify** - `.venv/Scripts/python.exe -m pytest tests`.
3. **EXE** - `.venv/Scripts/python.exe scripts/build_exe.py` -> `dist/ArbBot.exe`.
4. **Push** - commit, then `git push origin main`.

`.github/workflows/` is git-ignored on purpose (the token has no `workflow` scope).
Never commit it.
