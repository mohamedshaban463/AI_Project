import random
import time
from typing import Optional, Tuple

from cubic_game import CubicGame, Player
from heuristic import HeuristicEvaluator


class AIPlayer:
    def __init__(self, difficulty: str = 'hard', time_limit: float = 2.0,
                 heuristic_type: str = 'h1', use_alpha_beta: bool = True):
        self.evaluator = HeuristicEvaluator(heuristic_type)
        self.heuristic_type = heuristic_type
        self.use_alpha_beta = use_alpha_beta
        self.difficulty = difficulty
        self.time_limit = time_limit
        self.nodes_evaluated = 0
        self.move_time = 0

        if difficulty == 'easy':
            self.max_depth = 2
        elif difficulty == 'medium':
            self.max_depth = 3
        else:
            self.max_depth = 4

    def get_move(self, game: CubicGame) -> Optional[Tuple[int, int, int]]:
        start_time = time.time()
        self.nodes_evaluated = 1

        available_moves = game.get_available_moves()
        if not available_moves:
            return None

        if self.difficulty == 'easy' and random.random() < 0.3:
            self.move_time = time.time() - start_time
            return random.choice(available_moves)

        winning_move = self.evaluator.find_winning_move(game, Player.AI)
        if winning_move:
            self.move_time = time.time() - start_time
            return winning_move

        blocking_move = self.evaluator.find_blocking_move(game, Player.AI)
        if blocking_move and self.difficulty != 'easy':
            self.move_time = time.time() - start_time
            return blocking_move

        if len(available_moves) == 64:
            center_moves = [
                (1, 1, 1), (1, 1, 2), (1, 2, 1), (1, 2, 2),
                (2, 1, 1), (2, 1, 2), (2, 2, 1), (2, 2, 2)
            ]
            self.move_time = time.time() - start_time
            return random.choice(center_moves)

        moves_remaining = len(available_moves)
        if moves_remaining <= 10:
            target_depth = min(self.max_depth + 2, 6)
        elif moves_remaining <= 20:
            target_depth = min(self.max_depth + 1, 5)
        else:
            target_depth = self.max_depth

        ordered_moves = self._order_moves(game, available_moves, Player.AI)
        best_move = ordered_moves[0]

        for current_depth in range(1, target_depth + 1):
            if time.time() - start_time >= self.time_limit:
                break

            if best_move in ordered_moves:
                ordered_moves.remove(best_move)
                ordered_moves.insert(0, best_move)

            iter_best_score = float('-inf')
            iter_best_move = None
            alpha = float('-inf')
            beta = float('inf')
            timed_out = False

            for move in ordered_moves:
                if time.time() - start_time >= self.time_limit:
                    timed_out = True
                    break

                x, y, z = move
                game.board[x, y, z] = Player.AI.value
                score = self._minimax(game, current_depth - 1, alpha, beta, False)
                game.board[x, y, z] = Player.EMPTY.value

                if score > iter_best_score:
                    iter_best_score = score
                    iter_best_move = move

                alpha = max(alpha, iter_best_score)

            if iter_best_move is not None and (not timed_out or best_move is None):
                best_move = iter_best_move

            if iter_best_score >= 9000:
                break

        self.move_time = time.time() - start_time
        return best_move

    def _minimax(self, game: CubicGame, depth: int, alpha: float,
                 beta: float, is_maximizing: bool) -> float:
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
            best_score = float('-inf')
            for x, y, z in moves:
                game.board[x, y, z] = player.value
                score = self._minimax(game, depth - 1, alpha, beta, False)
                game.board[x, y, z] = Player.EMPTY.value
                best_score = max(best_score, score)
                alpha = max(alpha, best_score)
                if self.use_alpha_beta and beta <= alpha:
                    break
            return best_score

        best_score = float('inf')
        for x, y, z in moves:
            game.board[x, y, z] = player.value
            score = self._minimax(game, depth - 1, alpha, beta, True)
            game.board[x, y, z] = Player.EMPTY.value
            best_score = min(best_score, score)
            beta = min(beta, best_score)
            if self.use_alpha_beta and beta <= alpha:
                break
        return best_score

    def _order_moves(self, game: CubicGame, moves: list, player: Player) -> list:
        move_scores = []

        for move in moves:
            x, y, z = move
            center_bonus = sum(10 for coord in (x, y, z) if coord in (1, 2))

            game.board[x, y, z] = player.value
            heuristic_score = self.evaluator.evaluate(game, Player.AI)
            game.board[x, y, z] = Player.EMPTY.value

            if player == Player.AI:
                move_scores.append((move, heuristic_score + center_bonus))
            else:
                move_scores.append((move, heuristic_score - center_bonus))

        move_scores.sort(key=lambda item: item[1], reverse=(player == Player.AI))
        return [move for move, _ in move_scores]

    def get_statistics(self) -> dict:
        return {
            'nodes_evaluated': self.nodes_evaluated,
            'time_seconds': round(self.move_time, 3),
            'nodes_per_second': (
                int(self.nodes_evaluated / self.move_time) if self.move_time > 0 else 0
            )
        }
