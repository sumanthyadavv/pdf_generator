"""Rebuild content-addressed labels for an existing corpus."""
from pathlib import Path
import argparse
from generate_corpus import make_ground_truth
p = argparse.ArgumentParser(); p.add_argument("out", nargs="?", type=Path, default=Path("output")); a = p.parse_args(); make_ground_truth(a.out)
print(f"Wrote {a.out / 'ground_truth.csv'}")
