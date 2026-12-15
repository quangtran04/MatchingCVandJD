"""Run the validated query-bootstrap CLI from the project root."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from scripts.bootstrap_compare import main

if __name__ == "__main__":
    raise SystemExit(main())
