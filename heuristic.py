import numpy as np
from typing import List, Optional, Tuple
from cubic_game import CubicGame, Player


class HeuristicEvaluator:
    def __init__(self, weights=None):
        self.weights = {
            'four_in_row': 10000,
            'three_in_row': 100,
            'two_in_row': 10,
            'one_in_row': 1,
            'center_control': 5,
            'blocking': 50,
        }

        if weights:
            self.weights.update(weights)
        
        self.lines = self._get_all_lines()
        assert len({tuple(l) for l in self.lines}) == 76, "expected 76 distinct lines"
        self.position_values = self._initialize_position_values()

    def _initialize_position_values(self) -> np.ndarray:
        counts = np.zeros((4,4,4))
        for line in self.lines:
            for x, y, z,in line:
                counts[x, y, z] += 1
        return counts / counts.max()

    def evaluate(self, game: CubicGame, player: Player) -> float:
        opponent = Player.AI if player == Player.HUMAN else Player.HUMAN

        winner = game.check_winner()
        if winner == player:
            return self.weights['four_in_row']
        elif winner == opponent:
            return -self.weights['four_in_row']

        score = 0.0

        for line in self.lines:
            line_score = self._evaluate_line(game, line, player, opponent)
            score += line_score

        score += self._evaluate_position_control(game, player, opponent)

        return score

    def _evaluate_line(self, game: CubicGame, line: List[Tuple[int, int, int]], 
                       player: Player, opponent: Player) -> float:
        values = [game.board[x, y, z] for x, y, z in line]

        player_count = values.count(player.value)
        opponent_count = values.count(opponent.value)

        if player_count > 0 and opponent_count > 0:
            return 0

        score = 0.0

        if opponent_count == 0:
            if player_count == 3:
                score += self.weights['three_in_row']
            elif player_count == 2:
                score += self.weights['two_in_row']
            elif player_count == 1:
               score += self.weights['one_in_row']

        if player_count == 0:
            if opponent_count == 3:
                score -= (self.weights['three_in_row'] + self.weights['blocking'])
            elif opponent_count == 2:
                score -= self.weights['two_in_row']
            elif opponent_count == 1:
                score -= self.weights['one_in_row']

        return score

    def _evaluate_position_control(self, game: CubicGame, 
                                   player: Player, opponent: Player) -> float:
        score = 0.0

        for x in range(4):
            for y in range(4):
                for z in range(4):
                    cell_value = game.board[x, y, z]
                    position_bonus = self.position_values[x, y, z] * self.weights['center_control']

                    if cell_value == player.value:
                        score += position_bonus
                    elif cell_value == opponent.value:
                        score -= position_bonus

        return score

    def _get_all_lines(self) -> List[List[Tuple[int, int, int]]]:
        lines = []

        for y in range(4):
            for z in range(4):
                lines.append([(x, y, z) for x in range(4)])

        for x in range(4):
            for z in range(4):
                lines.append([(x, y, z) for y in range(4)])

        for x in range(4):
            for y in range(4):
                lines.append([(x, y, z) for z in range(4)])

        for z in range(4):
            lines.append([(i, i, z) for i in range(4)])
            lines.append([(i, 3-i, z) for i in range(4)])

        for y in range(4):
            lines.append([(i, y, i) for i in range(4)])
            lines.append([(i, y, 3-i) for i in range(4)])

        for x in range(4):
            lines.append([(x, i, i) for i in range(4)])
            lines.append([(x, i, 3-i) for i in range(4)])

        lines.append([(i, i, i) for i in range(4)])
        lines.append([(i, i, 3-i) for i in range(4)])
        lines.append([(i, 3-i, i) for i in range(4)])
        lines.append([(i, 3-i, 3-i) for i in range(4)])

        return lines

    def find_winning_move(self, game: CubicGame, player: Player) -> Optional[Tuple[int, int, int]]:
        for move in game.get_available_moves():
            x, y, z = move
            game.make_move(x, y, z, player)

            if game.check_winner() == player:
                game.undo_move(x, y, z)
                return move

            game.undo_move(x, y, z)

        return None

    def find_blocking_move(self, game: CubicGame, player: Player) -> Optional[Tuple[int, int, int]]:
        opponent = Player.AI if player == Player.HUMAN else Player.HUMAN
        return self.find_winning_move(game, opponent)
