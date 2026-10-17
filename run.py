"""Run ArbBot desktop app. Usage: python run.py"""
import sys
from pathlib import Path

# Ensure project root is cwd
root = Path(__file__).resolve().parent
sys.path.insert(0, str(root))

from src.app.main import main
sys.exit(main())
