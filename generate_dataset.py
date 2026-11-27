import argparse
import csv
import glob
import os

import numpy as np

from cubic_game import CubicGame, Player
from heuristic import HeuristicEvaluator


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default=None)
    args = ap.parse_args()
    out = args.out or os.path.join(args.results, "dataset.csv")

    files = sorted(glob.glob(os.path.join(args.results, "*_positions.csv")))
    if not files:
        raise SystemExit(f"No *_positions.csv files in {args.results}. Run runner.py first.")

    boards = {}
    for path in files:
        with open(path, newline="") as f:
            for row in csv.DictReader(f):
                entry = boards.setdefault(row["board"], {
                    "last_mover": row["last_mover"],
                    "times_seen": 0, "first_wins": 0, "second_wins": 0, "draws": 0,
                })
                entry["times_seen"] += 1
                key = {"first_wins": "first_wins", "second_wins": "second_wins",
                       "draw": "draws"}[row["outcome"]]
                entry[key] += 1

    evaluator = HeuristicEvaluator()
    game = CubicGame()
    rows = []
    for board_str, info in boards.items():
        game.board = np.array([int(c) for c in board_str], dtype=int).reshape(4, 4, 4)
        score = evaluator.evaluate(game, Player.HUMAN)
        rows.append({
            "board": board_str,
            "cells_filled": sum(c != "0" for c in board_str),
            "last_mover": info["last_mover"],
            "heuristic_first": round(float(score), 2),
            "times_seen": info["times_seen"],
            "first_wins": info["first_wins"],
            "second_wins": info["second_wins"],
            "draws": info["draws"],
        })

    rows.sort(key=lambda r: (r["cells_filled"], r["board"]))
    with open(out, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)
    print(f"{len(rows)} unique boards from {len(files)} file(s) -> {out}")


if __name__ == "__main__":
    main()
