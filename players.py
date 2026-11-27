import random

from ai_player import AIPlayer
from cubic_game import Player


class RandomPlayer:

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
    size = 1
    if depth > 0 and empties > 0:
        size += empties * _subtree_size(empties - 1, depth - 1)
    return size


class CountingAIPlayer(AIPlayer):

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

    def __init__(self, depth, time_limit=None):
        self.depth = depth
        self.name = f"minimax_d{depth}"
        self.ai = CountingAIPlayer("hard", time_limit=time_limit or 1e9)
        self.ai.max_depth = depth 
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
    spec = spec.strip().lower()
    if spec == "random":
        return RandomPlayer(seed)
    if spec.startswith("minimax:"):
        return MinimaxPlayer(int(spec.split(":", 1)[1]))
    raise ValueError(f"Unknown player '{spec}'. Use 'random' or 'minimax:N'.")
