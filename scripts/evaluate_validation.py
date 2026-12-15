"""Compatibility entry point; independent ground truth is now mandatory.

The old automatic section reader is not a ground-truth generator.
"""
from scripts.reproduce import main

if __name__ == "__main__":
    raise SystemExit(main())
