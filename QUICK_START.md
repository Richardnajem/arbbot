# ArbBot Quick Start Guide

## Running the Application

### Option 1: Run the Executable (One-Click)
Double-click `dist\ArbBot.exe` to launch the application.

The executable is self-contained and includes all dependencies.

### Option 2: Run from Source
```bash
python run.py
```

Or:
```bash
python -m src.app.main
```

## Features

- **Crypto Tab**: Shows arbitrage opportunities across cryptocurrency exchanges (Binance, Kraken, Coinbase)
- **Stocks Tab**: Shows price discrepancies across free stock data sources (Yahoo Finance, Stooq) - labeled as "indicative (delayed)"
- **Sports Betting Tab**: Shows sports betting surebet opportunities (demo mode by default)
- **Settings button**: Available in the top header bar; opens a dialog for API keys and other options (keys stored locally in `.arbbot_secrets.json`)

## Configuration

Configuration files are in `config/`:
- `config.yaml` - Main application settings
- `exchanges.yaml` - Exchange configurations

## Building the Executable

To rebuild the executable:
```bash
python scripts/build_exe.py
```

The executable will be created in `dist/ArbBot.exe`

## Requirements

All dependencies are included in `requirements.txt` and have been installed.

## Testing

Run tests:
```bash
python -m pytest tests/ -v
```

Or run the quick test:
```bash
python test_app.py
```
