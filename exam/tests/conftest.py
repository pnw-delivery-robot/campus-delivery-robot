"""Lets the tests import the exam's own modules, which lie one folder up."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
