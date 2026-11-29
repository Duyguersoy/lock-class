"""Run the transport-independent regression suite with the standard library."""

import sys
import unittest
from pathlib import Path


def main():
    root = Path(__file__).resolve().parents[1]
    sys.path.insert(0, str(root))
    tests = root / "tests"
    suite = unittest.TestSuite()
    for group in ("capacity", "class_lock", "confidence", "history_transaction", "reattach", "validation"):
        suite.addTests(unittest.defaultTestLoader.discover(str(tests), pattern=f"test_{group}.py"))
    return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


if __name__ == "__main__":
    sys.exit(main())
