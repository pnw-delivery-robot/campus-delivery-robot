"""Run from this folder without installing: python -m pytest -q test"""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(ROOT / "cart_navigation"), str(ROOT / "cart_perception")]
