# ArbBot

A desktop **arbitrage scanner** (PySide6) with three tabs:

- **Crypto** — cross-exchange price gaps (Binance, Kraken, Coinbase via `ccxt`).
- **Stocks** — discrepancies across free data sources (Yahoo, Stooq), explicitly
  labelled *indicative (delayed)*.
- **Sports betting** — surebet scanning; **demo mode by default**.

Stack: Python · PySide6 (Qt) · ccxt · pandas/numpy · requests · PyYAML · optional
local AI via LM Studio/Qwen-compatible models.

## Quick start

```bash
.venv/Scripts/python.exe run.py     # the isolated environment created for this repo
```

## Verify

```bash
.venv/Scripts/python.exe -m pytest tests -v
```

## Build the EXE

```bash
.venv/Scripts/python.exe scripts/build_exe.py    # → dist/ArbBot.exe (PyInstaller, see ArbBot.spec)
```

## Release

```bat
release.bat --check      :: preflight only
release.bat              :: bump → verify → commit + push → GitHub release
```

## Layout

| Path | What it is |
|---|---|
| `run.py` / `src/app/main.py` | Launch the app |
| `src/app/ui/` | Qt UI: main window, dialogs, opportunity table, pages, theme |
| `src/arbitrage/detector.py` | Core opportunity detection |
| `src/providers/` | One provider per source/strategy (implements `base.py`) |
| `src/trading/orchestrator.py` | Execution orchestration |
| `config/config.yaml`, `config/exchanges.yaml` | App + exchange configuration |
| `tests/` | Pytest suite |

## Editing with an AI

[`AGENTS.md`](./AGENTS.md) carries the **Where to edit** table (one row per change)
and the honesty rules — every opportunity states its source and whether it is live,
delayed or demo. Further reading: [`QUICK_START.md`](./QUICK_START.md),
[`PLAN.MD`](./PLAN.MD), [`TEST_PLAN.md`](./TEST_PLAN.md).

API keys go in `config/exchanges.yaml` / `.env` (never committed); `.env.example`
shows the shape.
