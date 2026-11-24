"""
Role 5: graphs and summary tables from the runner's CSV files.

Usage:
    python analyze_results.py --results results --out figures

Makes (in --out):
    depth_vs_time.png          mean seconds per move for each search depth
    depth_vs_nodes.png         mean nodes per move for each search depth
    depth_vs_evaluations.png   mean heuristic evaluations per move (this is
                               what the time actually follows)
    pruned_vs_total_nodes.png  total nodes (without pruning) vs nodes pruned by
                               alpha-beta, per depth. Both are ESTIMATES: the
                               pruned count assumes the skipped parts of the
                               tree contain no finished games.
    summary_matchups.csv       wins / draws / average moves per matchup
    summary_depth.csv          the numbers behind the three graphs

Only moves where a search actually ran are used (nodes > 1). Moves that were
an instant win, an instant block or the opening book are skipped.
The depth is the CONFIGURED depth. AIPlayer searches 1 to 2 plies deeper when
few cells are empty, so say this in the report.
"""

import argparse
import csv
import glob
import os
import re
from collections import defaultdict

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import FuncFormatter

SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e6e5e1"
BLUE, ORANGE = "#2a78d6", "#eb6834"   # categorical slots 1 and 2


def read_rows(pattern):
    rows = []
    for path in sorted(glob.glob(pattern)):
        with open(path, newline="") as f:
            rows.extend(csv.DictReader(f))
    return rows


def mean(values):
    return sum(values) / len(values) if values else 0.0


def depth_stats(turns):
    stats = defaultdict(lambda: {"sec": [], "nodes": [], "cut": [], "pruned": [], "evals": []})
    for r in turns:
        m = re.fullmatch(r"minimax_d(\d+)", r["player"])
        if not m or int(r["nodes"]) <= 1:
            continue
        d = int(m.group(1))
        stats[d]["sec"].append(float(r["seconds"]))
        stats[d]["nodes"].append(int(r["nodes"]))
        # older result files do not have these columns, so use .get
        if r.get("cutoffs", "") != "":
            stats[d]["cut"].append(int(r["cutoffs"]))
        if r.get("pruned_nodes_est", "") != "":
            stats[d]["pruned"].append(int(r["pruned_nodes_est"]))
        if r.get("evaluations", "") != "":
            stats[d]["evals"].append(int(r["evaluations"]))
    return stats


def new_axes(title, xlabel, ylabel):
    fig, ax = plt.subplots(figsize=(7, 4.2), dpi=200)
    fig.patch.set_facecolor(SURFACE)
    ax.set_facecolor(SURFACE)
    ax.set_title(title, color=INK, fontsize=12, loc="left", pad=12)
    ax.set_xlabel(xlabel, color=INK2, fontsize=10)
    ax.set_ylabel(ylabel, color=INK2, fontsize=10)
    ax.tick_params(colors=INK2, labelsize=9, length=0)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.yaxis.grid(True, color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)
    return fig, ax


def line_chart(depths, values, title, ylabel, path, fmt):
    fig, ax = new_axes(title, "Search depth (configured)", ylabel)
    ax.plot(depths, values, color=BLUE, linewidth=2, marker="o", markersize=9,
            markeredgecolor=SURFACE, markeredgewidth=2)
    for x, y in zip(depths, values):
        ax.annotate(fmt(y), (x, y), textcoords="offset points", xytext=(0, 11),
                    ha="center", color=INK, fontsize=9)
    ax.set_xticks(depths)
    ax.set_ylim(0, max(values) * 1.2)
    ax.margins(x=0.12)
    fig.tight_layout()
    fig.savefig(path, facecolor=SURFACE)
    plt.close(fig)


def compact(v):
    v = float(v)
    if v >= 1e6:
        return f"{v / 1e6:.1f}M"
    if v >= 1e3:
        return f"{v / 1e3:.1f}K"
    return f"{v:.0f}"


def pruned_chart(depths, totals, pruned, path):
    """Log scale, so every depth is visible even though counts grow ~50x per level."""
    fig, ax = new_axes("Pruned nodes vs total nodes per move (log scale)",
                       "Search depth (configured)", "Mean nodes per move (estimate, log scale)")
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: compact(v)))
    ax.yaxis.set_minor_formatter(FuncFormatter(lambda v, _: ""))
    idx = list(range(len(depths)))
    w = 0.3
    ax.bar([i - 0.17 for i in idx], totals, width=w, color=BLUE, edgecolor=SURFACE,
           linewidth=2, label="Total nodes without pruning")
    ax.bar([i + 0.17 for i in idx], [max(p, 0.0) for p in pruned], width=w, color=ORANGE,
           edgecolor=SURFACE, linewidth=2, label="Pruned by alpha-beta")
    for i, (t, p) in enumerate(zip(totals, pruned)):
        ax.annotate(compact(t), (i - 0.17, max(t, 1)), textcoords="offset points",
                    xytext=(0, 4), ha="center", color=INK, fontsize=8)
        ax.annotate(compact(p), (i + 0.17, max(p, 1)), textcoords="offset points",
                    xytext=(0, 4), ha="center", color=INK, fontsize=8)
    ax.set_xticks(idx)
    ax.set_xticklabels([f"{d}\n{(p / t * 100 if t else 0):.1f}% pruned"
                        for d, t, p in zip(depths, totals, pruned)])
    ax.set_ylim(1, max(totals) * 8)
    leg = ax.legend(frameon=False, fontsize=9, loc="upper left")
    for text in leg.get_texts():
        text.set_color(INK2)
    fig.tight_layout()
    fig.savefig(path, facecolor=SURFACE)
    plt.close(fig)


def write_csv(path, rows):
    if rows:
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--results", default="results")
    ap.add_argument("--out", default="figures")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    games = read_rows(os.path.join(args.results, "*_games.csv"))
    turns = read_rows(os.path.join(args.results, "*_turns.csv"))
    if not games:
        raise SystemExit(f"No *_games.csv files in {args.results}. Run runner.py first.")

    # ---- matchup table
    by_match = defaultdict(list)
    for g in games:
        by_match[(g["player_A"], g["player_B"])].append(g)
    summary = []
    for (a, b), rows in sorted(by_match.items()):
        n = len(rows)
        wa = sum(r["winner"] == "A" for r in rows)
        wb = sum(r["winner"] == "B" for r in rows)
        summary.append({
            "player_A": a, "player_B": b, "games": n,
            "A_wins": wa, "B_wins": wb, "draws": n - wa - wb,
            "A_win_rate": round(wa / n, 3),
            "avg_moves": round(mean([int(r["moves"]) for r in rows]), 1),
            "avg_game_seconds": round(mean([float(r["total_seconds"]) for r in rows]), 2),
        })
    write_csv(os.path.join(args.out, "summary_matchups.csv"), summary)
    print("Matchups:")
    for s in summary:
        print(f"  {s['player_A']} vs {s['player_B']}: {s['games']} games, "
              f"A {s['A_wins']} / B {s['B_wins']} / draws {s['draws']}")

    # ---- depth table and graphs
    stats = depth_stats(turns)
    if not stats:
        print("No searched minimax moves found, so no depth graphs were made.")
        return
    depths = sorted(stats)
    secs = [mean(stats[d]["sec"]) for d in depths]
    nodes = [mean(stats[d]["nodes"]) for d in depths]
    cuts = [mean(stats[d]["cut"]) if stats[d]["cut"] else None for d in depths]
    prunes = [mean(stats[d]["pruned"]) if stats[d]["pruned"] else None for d in depths]
    evals = [mean(stats[d]["evals"]) if stats[d]["evals"] else None for d in depths]

    def rnd(v, n=1):
        return "" if v is None else round(v, n)

    write_csv(os.path.join(args.out, "summary_depth.csv"), [
        {"depth": d, "searched_moves": len(stats[d]["sec"]),
         "mean_seconds_per_move": round(secs[i], 4),
         "mean_nodes_visited": round(nodes[i], 1),
         "mean_cutoffs": rnd(cuts[i]),
         "mean_pruned_nodes_est": rnd(prunes[i]),
         "mean_total_nodes_without_pruning_est": rnd(None if prunes[i] is None else nodes[i] + prunes[i]),
         "pruned_share_est": rnd(None if prunes[i] is None else prunes[i] / (nodes[i] + prunes[i]), 3),
         "mean_heuristic_evaluations": rnd(evals[i])}
        for i, d in enumerate(depths)])

    line_chart(depths, secs, "Response time per move by search depth",
               "Mean seconds per move", os.path.join(args.out, "depth_vs_time.png"),
               lambda v: f"{v:.2f} s")
    line_chart(depths, nodes, "Nodes searched per move by search depth",
               "Mean nodes per move", os.path.join(args.out, "depth_vs_nodes.png"),
               lambda v: f"{v:,.0f}")
    if all(e is not None for e in evals):
        line_chart(depths, evals, "Heuristic evaluations per move by search depth",
                   "Mean evaluate() calls per move",
                   os.path.join(args.out, "depth_vs_evaluations.png"),
                   lambda v: f"{v:,.0f}")

    if all(p is not None for p in prunes):
        totals = [nodes[i] + prunes[i] for i in range(len(depths))]
        pruned_chart(depths, totals, prunes, os.path.join(args.out, "pruned_vs_total_nodes.png"))
    else:
        print("The result files have no pruned-node data, so pruned_vs_total_nodes.png was "
              "skipped. Re-run runner.py with the new players.py.")
    print(f"Graphs and tables saved in {args.out}/")


if __name__ == "__main__":
    main()
