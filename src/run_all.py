"""Reproduce all tables, figures and network statistics from the movement CSV."""
from pathlib import Path
import subprocess
import sys

if __name__ == "__main__":
    for script in ("analysis.py", "build.py", "plot_network.py"):
        print(f"Running {script}", flush=True)
        subprocess.run([sys.executable, str(Path(__file__).with_name(script))], check=True)
