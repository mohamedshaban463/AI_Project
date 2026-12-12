"""
Role 5: tables and graphs from the runner's CSV files.

Usage:
    python analyze_results.py --results results --out figures

Makes (in --out):
    summary_matchups.csv             wins / draws / average moves per matchup
    summary_depth.csv                one row per heuristic and depth (alpha-beta on)
    summary_pruning_check.csv        measured full tree (no-pruning runs) vs the estimate
    time_per_move_by_depth.png       mean seconds per move, log scale, heuristics 1 and 2
    depth_vs_nodes.png               mean nodes visited per move, heuristics 1 and 2
    depth_vs_evaluations.png         mean heuristic evaluations per move
    nodes_pruning_by_depth.png       nodes per move with and without alpha-beta (h1)
    nodes_pruning_by_depth_h2.png    the same for heuristic 2

Player names understood: minimax_d2 (heuristic 1), minimax_d2_h2 (heuristic 2) and
minimax_d2_nopruning (plain minimax, no alpha-beta). Moves where no search ran
(instant win, instant block, opening book: nodes <= 1) are skipped.

The "full tree" bar uses a MEASURED node count when a no-pruning run exists for that
depth (same seeds, same games). Otherwise it is estimated: visited nodes plus the
estimated nodes skipped by alpha-beta (assumes the skipped parts contain no finished
games), and the bar is hatched and marked "est.".

The depth is the CONFIGURED depth. AIPlayer searches 1 to 2 plies deeper when few
cells are empty.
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
from matplotlib.ticker import FuncFormatter, LogLocator

SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#52514e", "#e6e5e1"
BLUE, ORANGE = "#2a78d6", "#eb6834"   # categorical slots 1 and 2
SERIES_COLOR = {"h1": BLUE, "h2": ORANGE}
NAME = re.compile(r"minimax_d(\d+)(?:_(h\d))?(_nopruning)?")


def mean(values):
    return sum(values) / len(values) if values else 0.0


def compact(v):
    v = float(v)
    if v >= 1e6:
        return f"{v / 1e6:.1f}M"
    if v >= 1e3:
        return f"{v / 1e3:.1f}K"
    return f"{v:.0f}"


def read_rows(pattern):
    rows = []
    for path in sorted(glob.glob(pattern)):
        with open(path, newline="") as f:
            for r in csv.DictReader(f):
                r["_file"] = os.path.basename(path)
                rows.append(r)
    return rows


def write_csv(path, rows):
    if rows:
        with open(path, "w", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
            writer.writeheader()
            writer.writerows(rows)


def load_turns(turns):
    """rows[(heuristic, depth, pruning, vs_random)] -> turns where a search ran."""
    rows = defaultdict(list)
    for r in turns:
        m = NAME.fullmatch(r["player"])
        if not m or int(r["nodes"]) <= 1:
            continue
        key = (m.group(2) or "h1", int(m.group(1)), "off" if m.group(3) else "on",
               "_vs_random_" in r["_file"])
        rows[key].append(r)
    return rows


def pruned_on(rows, h, d):
    """alpha-beta ON, all opponents."""
    return rows.get((h, d, "on", True), []) + rows.get((h, d, "on", False), [])


def ints(rows, column):
    # older result files do not have every column, so skip empty values
    return [int(r[column]) for r in rows if r.get(column, "") != ""]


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


def finish(fig, ax, path, legend=True):
    if legend:
        leg = ax.legend(frameon=False, fontsize=9, loc="upper left")
        for text in leg.get_texts():
            text.set_color(INK2)
    fig.tight_layout()
    fig.savefig(path, facecolor=SURFACE)
    plt.close(fig)


def line_chart(series, title, ylabel, path, fmt, log=False):
    """series = {"h1": (depths, values), "h2": (depths, values)}."""
    fig, ax = new_axes(title, "Search depth (configured)", ylabel)
    by_depth, all_values = defaultdict(list), []
    for name, (depths, values) in sorted(series.items()):
        ax.plot(depths, values, color=SERIES_COLOR.get(name, BLUE), linewidth=2, marker="o",
                markersize=9, markeredgecolor=SURFACE, markeredgewidth=2,
                label=f"Heuristic {name[1:]}")
        for x, y in zip(depths, values):
            by_depth[x].append((y, name))
        all_values += values
    # at each depth the higher value is labelled above its point, the lower one below
    for x, pts in by_depth.items():
        pts.sort(reverse=True)
        for rank, (y, _) in enumerate(pts):
            ax.annotate(fmt(y), (x, y), textcoords="offset points",
                        xytext=(0, 11 if rank == 0 else -19), ha="center", color=INK, fontsize=9)
    ax.set_xticks(sorted(by_depth))
    if log:
        ax.set_yscale("log")
        ax.set_ylim(min(all_values) / 4, max(all_values) * 4)
        ax.yaxis.set_major_locator(LogLocator(base=10))
        ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: f"{v:g}"))
        ax.yaxis.set_minor_formatter(FuncFormatter(lambda v, _: ""))
    else:
        top = max(all_values)
        ax.set_ylim(-0.1 * top, top * 1.2)
        ax.set_yticks([t for t in ax.get_yticks() if t >= 0])
        ax.margins(x=0.12)
    finish(fig, ax, path, legend=len(series) > 1)


def nodes_chart(rows, h, path):
    depths = sorted({d for (hh, d, p, _) in rows if hh == h and p == "on"})
    full, visited, measured = [], [], []
    for d in depths:
        on, off = rows.get((h, d, "on", True), []), rows.get((h, d, "off", True), [])
        if on and off:   # same seeds, same games: exact comparison
            vis, tot, ok = mean(ints(on, "nodes")), mean(ints(off, "nodes")), True
        else:
            src = pruned_on(rows, h, d)
            vis = mean(ints(src, "nodes"))
            tot, ok = vis + mean(ints(src, "pruned_nodes_est")), False
        visited.append(vis)
        full.append(tot)
        measured.append(ok)
    fig, ax = new_axes(f"Nodes per move with and without alpha-beta pruning (heuristic {h[1:]})",
                       "Search depth", "Mean nodes per move (log scale)")
    ax.set_yscale("log")
    ax.yaxis.set_major_formatter(FuncFormatter(lambda v, _: compact(v)))
    ax.yaxis.set_minor_formatter(FuncFormatter(lambda v, _: ""))
    w = 0.3
    for i in range(len(depths)):
        ax.bar(i - 0.17, full[i], width=w, color=BLUE, edgecolor=SURFACE, linewidth=2,
               hatch=None if measured[i] else "////", alpha=1.0 if measured[i] else 0.55)
        ax.bar(i + 0.17, visited[i], width=w, color=ORANGE, edgecolor=SURFACE, linewidth=2)
        for x, v in ((i - 0.17, full[i]), (i + 0.17, visited[i])):
            ax.annotate(compact(v), (x, v), textcoords="offset points", xytext=(0, 4),
                        ha="center", color=INK2, fontsize=8)
    ax.set_xticks(range(len(depths)))
    ax.set_xticklabels([f"{d}\n{(1 - visited[i] / full[i]) * 100:.1f}% pruned"
                        + ("" if measured[i] else " (est.)") for i, d in enumerate(depths)])
    ax.set_ylim(1, max(full) * 8)
    handles = [plt.Rectangle((0, 0), 1, 1, color=BLUE), plt.Rectangle((0, 0), 1, 1, color=ORANGE)]
    labels = ["Without pruning (full tree)", "With alpha-beta (visited)"]
    if not all(measured):
        handles.insert(1, plt.Rectangle((0, 0), 1, 1, facecolor=BLUE, alpha=0.55, hatch="////",
                                        edgecolor=SURFACE))
        labels.insert(1, "Without pruning, estimated")
    leg = ax.legend(handles, labels, frameon=False, fontsize=9, loc="upper left")
    for text in leg.get_texts():
        text.set_color(INK2)
    finish(fig, ax, path, legend=False)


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

    # ---- depth tables
    rows = load_turns(turns)
    heuristics = [h for h in ("h1", "h2") if any(k[0] == h and k[2] == "on" for k in rows)]
    if not heuristics:
        print("No searched minimax moves found, so no depth graphs were made.")
        return

    def rnd(v, n=1):
        return "" if v is None else round(v, n)

    table, per_h = [], {}
    for h in heuristics:
        depths = sorted({d for (hh, d, p, _) in rows if hh == h and p == "on"})
        secs, nodes, evals = [], [], []
        for d in depths:
            src = pruned_on(rows, h, d)
            sec = mean([float(r["seconds"]) for r in src])
            nod = mean(ints(src, "nodes"))
            cut, pru, ev = ints(src, "cutoffs"), ints(src, "pruned_nodes_est"), ints(src, "evaluations")
            secs.append(sec)
            nodes.append(nod)
            evals.append(mean(ev) if ev else None)
            table.append({
                "heuristic": h, "depth": d, "searched_moves": len(src),
                "mean_seconds_per_move": round(sec, 4),
                "mean_nodes_visited": round(nod, 1),
                "mean_cutoffs": rnd(mean(cut) if cut else None),
                "mean_pruned_nodes_est": rnd(mean(pru) if pru else None),
                "mean_total_nodes_without_pruning_est": rnd(nod + mean(pru) if pru else None),
                "pruned_share_est": rnd(mean(pru) / (nod + mean(pru)) if pru else None, 3),
                "mean_heuristic_evaluations": rnd(mean(ev) if ev else None)})
        per_h[h] = (depths, secs, nodes, evals)
    write_csv(os.path.join(args.out, "summary_depth.csv"), table)

    # ---- measured full tree vs estimate (same games, vs Random)
    check = []
    for h in heuristics:
        for d in sorted({d for (hh, d, p, _) in rows if hh == h and p == "off"}):
            on, off = rows.get((h, d, "on", True), []), rows.get((h, d, "off", True), [])
            if on and off:
                check.append({
                    "heuristic": h, "depth": d, "searched_moves_pruned": len(on),
                    "searched_moves_nopruning": len(off),
                    "measured_full_tree": round(mean(ints(off, "nodes")), 1),
                    "estimated_full_tree": round(mean(ints(on, "nodes")) + mean(ints(on, "pruned_nodes_est")), 1),
                    "mean_seconds_pruned": round(mean([float(r["seconds"]) for r in on]), 4),
                    "mean_seconds_nopruning": round(mean([float(r["seconds"]) for r in off]), 4)})
    write_csv(os.path.join(args.out, "summary_pruning_check.csv"), check)

    # ---- graphs
    line_chart({h: (v[0], v[1]) for h, v in per_h.items()},
               "Mean time per move by search depth (alpha-beta on)",
               "Mean seconds per move (log scale)",
               os.path.join(args.out, "time_per_move_by_depth.png"),
               lambda v: f"{v:.2f} s" if v >= 0.01 else f"{v * 1000:.0f} ms", log=True)
    line_chart({h: (v[0], v[2]) for h, v in per_h.items()},
               "Nodes searched per move by search depth", "Mean nodes per move",
               os.path.join(args.out, "depth_vs_nodes.png"), lambda v: f"{v:,.0f}")
    if all(e is not None for v in per_h.values() for e in v[3]):
        line_chart({h: (v[0], v[3]) for h, v in per_h.items()},
                   "Heuristic evaluations per move by search depth",
                   "Mean evaluate() calls per move",
                   os.path.join(args.out, "depth_vs_evaluations.png"), lambda v: f"{v:,.0f}")
    for h in heuristics:
        nodes_chart(rows, h, os.path.join(args.out, "nodes_pruning_by_depth.png" if h == "h1"
                                          else f"nodes_pruning_by_depth_{h}.png"))
    print(f"Graphs and tables saved in {args.out}/")


if __name__ == "__main__":
    main()
