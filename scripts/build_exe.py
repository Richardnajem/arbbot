"""Build ArbBot as a windowed Windows executable."""
import subprocess
import sys
from pathlib import Path

def build_exe():
    root = Path(__file__).resolve().parent.parent
    spec = root / "ArbBot.spec"
    try:
        subprocess.check_call(
            [
                sys.executable, "-m", "PyInstaller",
                "--clean",
                "--noconfirm",
                "--distpath", str(root / "dist"),
                "--workpath", str(root / "build"),
                str(spec),
            ],
            cwd=str(root),
        )
        print("Build complete. Executable: dist/ArbBot.exe")
    except subprocess.CalledProcessError as e:
        print(f"Build failed: {e}")
        sys.exit(1)

if __name__ == "__main__":
    build_exe()
