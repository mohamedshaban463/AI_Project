"""
Players used by the Role 5 experiment harness.

Put this file in the same folder as cubic_game.py and ai_player.py.

Every player has:
    get_move(game) -> (x, y, z)
    nodes_evaluated   search nodes visited during the last get_move call
    cutoffs           alpha-beta cutoff events during the last call (or None)
    pruned_nodes      ESTIMATED nodes skipped by alpha-beta during the last call (or None)
    evaluations       heuristic evaluate() calls, including move ordering (or None)
"""

import random

from ai_player import AIPlayer
from cubic_game import Player


class RandomPlayer:
    """Picks a uniformly random empty cell."""

    def __init__(self, seed=None):
        self.name = "random"
        self.depth = ""
        self.rng = random.Random(seed)
        self.nodes_evaluated = 0
        self.cutoffs = None
        self.pruned_nodes = None
        self.evaluations = None

    def reseed(self, seed):
        self.rng.seed(seed)

    def get_move(self, game):
        moves = game.get_available_moves()
        return self.rng.choice(moves) if moves else None


def _subtree_size(empties, depth):
    """
    Number of _minimax calls in a full (unpruned) subtree whose root is called
    with `depth` plies left and `empties` empty cells.
    """
    size = 1
    if depth > 0 and empties > 0:
        size += empties * _subtree_size(empties - 1, depth - 1)
    return size


class CountingAIPlayer(AIPlayer):
    """
    The team's AIPlayer plus three counters, without editing ai_player.py.

    _minimax below is the same search as AIPlayer._minimax (same moves, same
    node counts - run check_harness.py to confirm after any change to
    ai_player.py). It only adds counters:
        cutoffs      how many times alpha-beta stopped looking at a node
        pruned_nodes estimated number of nodes in the skipped subtrees. It
                     assumes the skipped subtrees contain no finished games,
                     so it is an estimate, not an exact count.
        evaluations  how many times heuristic.evaluate() ran (includes the
                     calls made while ordering moves, which nodes_evaluated
                     does not count)
    """

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.cutoffs = 0
        self.pruned_nodes = 0
        self.evaluations = 0
        real_evaluate = self.evaluator.evaluate

        def counted_evaluate(game, player):
            self.evaluations += 1
            return real_evaluate(game, player)

        self.evaluator.evaluate = counted_evaluate

    def get_move(self, game):
        self.cutoffs = 0
        self.pruned_nodes = 0
        self.evaluations = 0
        return super().get_move(game)

    def _record_cutoff(self, n_moves, index, depth):
        self.cutoffs += 1
        skipped = n_moves - index - 1
        if skipped > 0:
            # each skipped move would have been a call with depth-1 plies left
            # and n_moves-1 empty cells
            self.pruned_nodes += skipped * _subtree_size(n_moves - 1, depth - 1)

    def _minimax(self, game, depth, alpha, beta, is_maximizing):
        self.nodes_evaluated += 1

        winner = game.check_winner()
        if winner == Player.AI:
            return 10000 + depth
        if winner == Player.HUMAN:
            return -10000 - depth
        if game.is_board_full():
            return 0
        if depth == 0:
            return self.evaluator.evaluate(game, Player.AI)

        player = Player.AI if is_maximizing else Player.HUMAN
        moves = self._order_moves(game, game.get_available_moves(), player)

        if is_maximizing:
            best_score = float("-inf")
            for i, (x, y, z) in enumerate(moves):
                game.board[x, y, z] = player.value
                score = self._minimax(game, depth - 1, alpha, beta, False)
                game.board[x, y, z] = Player.EMPTY.value
                best_score = max(best_score, score)
                alpha = max(alpha, best_score)
                if beta <= alpha:
                    self._record_cutoff(len(moves), i, depth)
                    break
            return best_score

        best_score = float("inf")
        for i, (x, y, z) in enumerate(moves):
            game.board[x, y, z] = player.value
            score = self._minimax(game, depth - 1, alpha, beta, True)
            game.board[x, y, z] = Player.EMPTY.value
            best_score = min(best_score, score)
            beta = min(beta, best_score)
            if beta <= alpha:
                self._record_cutoff(len(moves), i, depth)
                break
        return best_score


class MinimaxPlayer:
    """
    Wraps the team's search with a fixed depth and no time limit, so results
    depend on depth only, not on how fast the computer is.

    Note: AIPlayer deepens the search by 1 when 20 or fewer cells are empty
    and by 2 when 10 or fewer are empty. So "depth 2" really plays at depth 3
    and 4 near the end of a game. Mention this in the report.
    """

    def __init__(self, depth, time_limit=None):
        self.depth = depth
        self.name = f"minimax_d{depth}"
        self.ai = CountingAIPlayer("hard", time_limit=time_limit or 1e9)
        self.ai.max_depth = depth  # overrides the depth set by the difficulty

    @property
    def nodes_evaluated(self):
        return self.ai.nodes_evaluated

    @property
    def cutoffs(self):
        return self.ai.cutoffs

    @property
    def pruned_nodes(self):
        return self.ai.pruned_nodes

    @property
    def evaluations(self):
        return self.ai.evaluations

    def get_move(self, game):
        return self.ai.get_move(game)


def make_player(spec, seed=None):
    """'random' or 'minimax:N' (N = search depth) -> a player object."""
    spec = spec.strip().lower()
    if spec == "random":
        return RandomPlayer(seed)
    if spec.startswith("minimax:"):
        return MinimaxPlayer(int(spec.split(":", 1)[1]))
    raise ValueError(f"Unknown player '{spec}'. Use 'random' or 'minimax:N'.")
