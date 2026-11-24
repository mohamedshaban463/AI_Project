"""
Role 5: check that the harness still matches the team's code.

Run this after ANY change to ai_player.py, cubic_game.py or heuristic.py:
    python check_harness.py

Check 1: CountingAIPlayer picks the same move and visits the same number of
         nodes as the team's AIPlayer (so our counters do not change the search).
Check 2: visited nodes + estimated pruned nodes equals the node count of plain
         minimax (no pruning) on positions where nobody can win within 2 plies.
"""

import random

from ai_player import AIPlayer
from cubic_game import CubicGame, Player
from heuristic import HeuristicEvaluator
from players import CountingAIPlayer

CELLS = [(x, y, z) for x in range(4) for y in range(4) for z in range(4)]


def random_position(pieces, seed):
    rng = random.Random(seed)
    cells = CELLS[:]
    rng.shuffle(cells)
    game = CubicGame()
    player = Player.HUMAN
    for c in cells[:pieces]:
        game.board[c] = player.value
        player = Player.AI if player == Player.HUMAN else Player.HUMAN
    return game


def quiet(game, evaluator):
    """No one has won, and no line holds 3 pieces of one player (no win within 2 plies)."""
    if game.check_winner() is not None:
        return False
    for line in evaluator.lines:
        values = [game.board[c] for c in line]
        if values.count(1) >= 3 or values.count(2) >= 3:
            return False
    return True


def plain_count(game, depth, maximizing):
    """Number of _minimax calls with NO pruning (same finished-game checks)."""
    count = 1
    if game.check_winner() is not None or game.is_board_full() or depth == 0:
        return count
    player = Player.AI if maximizing else Player.HUMAN
    for x, y, z in game.get_available_moves():
        game.board[x, y, z] = player.value
        count += plain_count(game, depth - 1, not maximizing)
        game.board[x, y, z] = 0
    return count


def main():
    evaluator = HeuristicEvaluator()
    ok = True

    print("Check 1: same move and node count as the team's AIPlayer")
    tested = 0
    seed = 0
    while tested < 4:
        seed += 1
        game = random_position(10, seed)
        if not quiet(game, evaluator):
            continue
        tested += 1
        original = AIPlayer("hard", time_limit=1e9)
        original.max_depth = 2
        counting = CountingAIPlayer("hard", time_limit=1e9)
        counting.max_depth = 2
        move_a = original.get_move(game)
        move_b = counting.get_move(game)
        same = move_a == move_b and original.nodes_evaluated == counting.nodes_evaluated
        ok &= same
        print(f"  position {seed}: move {move_a} vs {move_b}, nodes "
              f"{original.nodes_evaluated} vs {counting.nodes_evaluated} -> "
              f"{'OK' if same else 'DIFFERENT'}")

    print("Check 2: visited + estimated pruned = plain minimax nodes (depth 2)")
    tested = 0
    seed = 100
    while tested < 4:
        seed += 1
        game = random_position(10, seed)
        if not quiet(game, evaluator):
            continue
        tested += 1
        ai = CountingAIPlayer("hard", time_limit=1e9)
        ai.nodes_evaluated = 0
        ai.pruned_nodes = 0
        ai._minimax(game, 2, float("-inf"), float("inf"), True)
        total = ai.nodes_evaluated + ai.pruned_nodes
        plain = plain_count(game, 2, True)
        same = total == plain
        ok &= same
        print(f"  position {seed}: visited {ai.nodes_evaluated} + pruned {ai.pruned_nodes} "
              f"= {total}, plain minimax {plain} -> {'OK' if same else 'DIFFERENT'}")

    print("\nALL CHECKS PASSED" if ok else "\nSOMETHING DIFFERS: tell the Role 2 owner and Role 5 (you).")


if __name__ == "__main__":
    main()
