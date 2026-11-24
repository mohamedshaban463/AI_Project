"""
Role 5 experiment runner: plays batches of games and saves the statistics.

Put this file next to cubic_game.py, ai_player.py and players.py.

Examples (run from that folder):
    python runner.py --a minimax:2 --b random --games 20 --seed 42
    python runner.py --a minimax:2 --b minimax:4 --games 10 --seed 42 --memory

Output (in --out, default "results"), tag = "<a>_vs_<b>":
    <tag>_games.csv  one row per game  (winner, moves, total time, memory)
    <tag>_turns.csv  one row per move  (player, cell, seconds, nodes, cutoffs,
                     estimated pruned nodes, heuristic evaluations)
    <tag>_positions.csv  the board after every move + the game outcome
                         (generate_dataset.py turns these into the dataset)

Players are called "A" and "B". The first mover alternates every game (A, B,
A, ...), because Qubic favours the player who moves first.
"""

import argparse
import csv
import os
import random
import time
import tracemalloc

import numpy as np

from cubic_game import CubicGame, Player
from players import make_player

FIRST_VALUE = Player.HUMAN.value   # 1 = the player who moves first
SECOND_VALUE = Player.AI.value     # 2 = the player who moves second


def view_for(game, mover_value):
    """
    The team's AIPlayer always thinks it is Player.AI (value 2) and the
    opponent is Player.HUMAN (value 1). So we show every player a board in
    which its own pieces are 2 and the opponent's are 1.
    """
    view = CubicGame()
    board = game.board
    if mover_value == SECOND_VALUE:
        view.board = board.copy()
    else:
        view.board = np.where(board == 1, 2, np.where(board == 2, 1, 0))
    return view


def board_string(board):
    """64 characters (0 empty, 1 first mover, 2 second mover); cell = x*16+y*4+z."""
    return "".join(str(int(v)) for v in board.flatten())


def play_game(player_a, player_b, first, game_id, seed, measure_memory=False):
    """Play one game. first = 'A' or 'B'. Returns (game_row, turn_rows, position_rows)."""
    random.seed(seed)  # AIPlayer uses the global random module
    for p in (player_a, player_b):
        if hasattr(p, "reseed"):
            p.reseed(seed)

    players = {"A": player_a, "B": player_b}
    order = ["A", "B"] if first == "A" else ["B", "A"]
    value = {order[0]: FIRST_VALUE, order[1]: SECOND_VALUE}

    game = CubicGame()
    turns = []
    positions = []
    winner = "draw"
    if measure_memory:
        tracemalloc.reset_peak()
    game_start = time.perf_counter()

    move_no = 0
    while True:
        slot = order[move_no % 2]
        player = players[slot]
        empty_before = int((game.board == 0).sum())

        view = view_for(game, value[slot])
        t0 = time.perf_counter()
        move = player.get_move(view)
        seconds = time.perf_counter() - t0

        if move is None or not game.make_move(*move, Player(value[slot])):
            raise RuntimeError(f"{player.name} returned an illegal move: {move}")

        cutoffs = player.cutoffs
        pruned = player.pruned_nodes
        evaluations = player.evaluations
        turns.append({
            "game_id": game_id,
            "turn": move_no + 1,
            "slot": slot,
            "player": player.name,
            "x": move[0], "y": move[1], "z": move[2],
            "empty_cells_before": empty_before,
            "seconds": round(seconds, 6),
            "nodes": player.nodes_evaluated,
            "cutoffs": "" if cutoffs is None else cutoffs,
            "pruned_nodes_est": "" if pruned is None else pruned,
            "evaluations": "" if evaluations is None else evaluations,
        })
        positions.append({
            "game_id": game_id,
            "turn": move_no + 1,
            "last_mover": "first" if value[slot] == FIRST_VALUE else "second",
            "board": board_string(game.board),
        })
        move_no += 1

        if game.check_winner() is not None:
            winner = slot
            break
        if game.is_board_full():
            break

    if winner == "draw":
        outcome = "draw"
    else:
        outcome = "first_wins" if winner == order[0] else "second_wins"
    for row in positions:
        row["outcome"] = outcome

    total = time.perf_counter() - game_start
    peak_kb = ""
    if measure_memory:
        peak_kb = round(tracemalloc.get_traced_memory()[1] / 1024, 1)

    game_row = {
        "game_id": game_id,
        "seed": seed,
        "first_mover": first,
        "player_A": player_a.name,
        "player_B": player_b.name,
        "winner": winner,
        "winner_name": {"A": player_a.name, "B": player_b.name}.get(winner, "draw"),
        "moves": move_no,
        "total_seconds": round(total, 4),
        "peak_memory_kb": peak_kb,
    }
    return game_row, turns, positions


def write_csv(path, rows):
    if not rows:
        return
    with open(path, "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        writer.writeheader()
        writer.writerows(rows)


def run_batch(spec_a, spec_b, games, seed, out_dir, measure_memory=False):
    os.makedirs(out_dir, exist_ok=True)
    player_a = make_player(spec_a, seed)
    player_b = make_player(spec_b, seed)
    tag = f"{spec_a}_vs_{spec_b}".replace(":", "")

    if measure_memory:
        tracemalloc.start()

    game_rows, turn_rows, position_rows = [], [], []
    for i in range(games):
        first = "A" if i % 2 == 0 else "B"
        g, t, p = play_game(player_a, player_b, first, i + 1, seed + i, measure_memory)
        game_rows.append(g)
        turn_rows.extend(t)
        position_rows.extend(p)
        print(f"game {i + 1}/{games}: first={first} winner={g['winner_name']} "
              f"moves={g['moves']} time={g['total_seconds']}s")

    if measure_memory:
        tracemalloc.stop()

    write_csv(os.path.join(out_dir, f"{tag}_games.csv"), game_rows)
    write_csv(os.path.join(out_dir, f"{tag}_turns.csv"), turn_rows)
    write_csv(os.path.join(out_dir, f"{tag}_positions.csv"), position_rows)

    wins_a = sum(r["winner"] == "A" for r in game_rows)
    wins_b = sum(r["winner"] == "B" for r in game_rows)
    draws = games - wins_a - wins_b
    print(f"\n{spec_a} (A) wins: {wins_a} | {spec_b} (B) wins: {wins_b} | draws: {draws}")
    print(f"Saved to {out_dir}/{tag}_games.csv and {tag}_turns.csv")
    return game_rows, turn_rows


def main():
    ap = argparse.ArgumentParser(description="Cubic experiment runner (Role 5)")
    ap.add_argument("--a", required=True, help="player A: 'random' or 'minimax:N'")
    ap.add_argument("--b", required=True, help="player B: 'random' or 'minimax:N'")
    ap.add_argument("--games", type=int, default=10)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--out", default="results")
    ap.add_argument("--memory", action="store_true",
                    help="record peak memory per game (slower)")
    args = ap.parse_args()
    run_batch(args.a, args.b, args.games, args.seed, args.out, args.memory)


if __name__ == "__main__":
    main()
