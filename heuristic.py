import numpy as np
from typing import List, Optional, Tuple
from cubic_game import CubicGame, Player


class HeuristicEvaluator:
    BASE_LINE_WEIGHTS = {
        "four_in_row": 10000.0,
        "three_in_row": 100.0,
        "two_in_row": 10.0,
        "one_in_row": 1.0,
        "blocking": 50.0,
    }

    DEFAULT_H1_WEIGHTS = dict(BASE_LINE_WEIGHTS)

    DEFAULT_H2_WEIGHTS = {
        **BASE_LINE_WEIGHTS,
        "center_control": 8.0,
        "fork_bonus": 220.0,
    }

    _FLAT_TO_COORD: Tuple[Tuple[int, int, int], ...] = tuple(
        (idx // 16, (idx % 16) // 4, idx % 4) for idx in range(64)
    )

    def __init__(self, heuristic_type: str = "h1", weights: Optional[dict] = None):
        self.lines = self._get_all_lines()
        assert len({tuple(line) for line in self.lines}) == 76, "Expected 76 distinct lines"
        self._flat_lines: Tuple[Tuple[int, int, int, int], ...] = tuple(
            tuple(x * 16 + y * 4 + z for x, y, z in line) for line in self.lines
        )
        self.position_values = self._initialize_position_values()
        self._flat_position_values: Tuple[float, ...] = tuple(
            float(v) for v in self.position_values.ravel()
        )
        self.set_heuristic(heuristic_type=heuristic_type, weights=weights)

    def set_heuristic(self, heuristic_type: str, weights: Optional[dict] = None):
        normalized = heuristic_type.lower().strip()
        if normalized not in ("h1", "h2"):
            raise ValueError(f"Unsupported heuristic_type '{heuristic_type}'. Use 'h1' or 'h2'.")

        base_weights = (
            dict(self.DEFAULT_H1_WEIGHTS)
            if normalized == "h1"
            else dict(self.DEFAULT_H2_WEIGHTS)
        )
        if weights:
            base_weights.update(weights)

        self.heuristic_type = normalized
        self.weights = base_weights

    def _initialize_position_values(self) -> np.ndarray:
        counts = np.zeros((4, 4, 4), dtype=float)
        for line in self.lines:
            for x, y, z in line:
                counts[x, y, z] += 1.0
        max_val = counts.max()
        return counts / max_val if max_val > 0 else counts
        
    @staticmethod
    def _opponent_of(player: Player) -> Player:
        if player == Player.HUMAN:
            return Player.AI
        if player == Player.AI:
            return Player.HUMAN
        raise ValueError(f"Expected Player.HUMAN or Player.AI, got {player}.")

    def evaluate(self, game: CubicGame, player: Player) -> float:
        opponent = self._opponent_of(player)
        board = np.ravel(game.board).tolist()
        if self.heuristic_type == "h1":
            return self._evaluate_h1(board, player.value, opponent.value)
        return self._evaluate_h2(board, player.value, opponent.value)
 
    def _evaluate_h1(self, board: List[int], p_val: int, o_val: int) -> float:
        score = 0.0
        w = self.weights
        w_four = w["four_in_row"]
        w_three = w["three_in_row"]
        w_two = w["two_in_row"]
        w_one = w["one_in_row"]
        w_block = w["blocking"]

        for i0, i1, i2, i3 in self._flat_lines:
            c0, c1, c2, c3 = board[i0], board[i1], board[i2], board[i3]
            p_count = (c0 == p_val) + (c1 == p_val) + (c2 == p_val) + (c3 == p_val)
            o_count = (c0 == o_val) + (c1 == o_val) + (c2 == o_val) + (c3 == o_val)

            if p_count > 0 and o_count > 0:
                continue

            if p_count > 0:
                if p_count == 4:
                    return w_four
                if p_count == 3:
                    score += w_three
                elif p_count == 2:
                    score += w_two
                else:
                    score += w_one
            elif o_count > 0:
                if o_count == 4:
                    return -w_four
                if o_count == 3:
                    score -= (w_three + w_block)
                elif o_count == 2:
                    score -= w_two
                else:
                    score -= w_one
                    
        return score

    def _evaluate_h2(self, board: List[int], p_val: int, o_val: int) -> float:
        score = 0.0
        w = self.weights
        w_four = w["four_in_row"]
        w_three = w["three_in_row"]
        w_two = w["two_in_row"]
        w_one = w["one_in_row"]
        w_block = w["blocking"]
        w_fork = w["fork_bonus"]
        w_center = w.get("center_control", 0.0)

        player_win_cells = set()
        opponent_win_cells = set()
        player_live_cells = set()
        opponent_live_cells = set()

        for i0, i1, i2, i3 in self._flat_lines:
            c0, c1, c2, c3 = board[i0], board[i1], board[i2], board[i3]
            p_count = (c0 == p_val) + (c1 == p_val) + (c2 == p_val) + (c3 == p_val)
            o_count = (c0 == o_val) + (c1 == o_val) + (c2 == o_val) + (c3 == o_val)

            if p_count > 0 and o_count > 0:
                continue

            if p_count > 0:
                if p_count == 4:
                    return w_four
                if p_count == 3:
                    score += w_three
                    player_win_cells.add(
                        i0 if c0 == 0 else (i1 if c1 == 0 else (i2 if c2 == 0 else i3))
                    )
                elif p_count == 2:
                    score += w_two
                else:
                    score += w_one

                if w_center != 0.0:
                    for idx, cell_val in ((i0, c0), (i1, c1), (i2, c2), (i3, c3)):
                        if cell_val == p_val:
                            player_live_cells.add(idx)

            elif o_count > 0:
                if o_count == 4:
                    return -w_four
                if o_count == 3:
                    score -= (w_three + w_block)
                    opponent_win_cells.add(
                        i0 if c0 == 0 else (i1 if c1 == 0 else (i2 if c2 == 0 else i3))
                    )
                elif o_count == 2:
                    score -= w_two
                else:
                    score -= w_one

                if w_center != 0.0:
                    for idx, cell_val in ((i0, c0), (i1, c1), (i2, c2), (i3, c3)):
                        if cell_val == o_val:
                            opponent_live_cells.add(idx)

        if len(player_win_cells) >= 2:
           score += (len(player_win_cells) - 1) * w_fork
        if len(opponent_win_cells) >= 2:
            score -= (len(opponent_win_cells) - 1) * w_fork
        if w_center != 0.0:
            pos_vals = self._flat_position_values
            for idx in player_live_cells:
                score += pos_vals[idx] * w_center
            for idx in opponent_live_cells:
                score -= pos_vals[idx] * w_center
             
        return score

    def _get_all_lines(self) -> List[List[Tuple[int, int, int]]]:
        lines: List[List[Tuple[int, int, int]]] = []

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
            lines.append([(i, 3 - i, z) for i in range(4)])

        for y in range(4):
            lines.append([(i, y, i) for i in range(4)])
            lines.append([(i, y, 3 - i) for i in range(4)])

        for x in range(4):
            lines.append([(x, i, i) for i in range(4)])
            lines.append([(x, i, 3 - i) for i in range(4)])

        lines.append([(i, i, i) for i in range(4)])
        lines.append([(i, i, 3 - i) for i in range(4)])
        lines.append([(i, 3 - i, i) for i in range(4)])
        lines.append([(i, 3 - i, 3 - i) for i in range(4)])
 

        return lines

    def find_winning_move(
        self, game: CubicGame, player: Player
    ) -> Optional[Tuple[int, int, int]]:
        p_val = player.value
        if p_val not in (Player.HUMAN.value, Player.AI.value):
            raise ValueError(f"Expected Player.HUMAN or Player.AI, got {player}.")

        board = np.ravel(game.board).tolist()
        for i0, i1, i2, i3 in self._flat_lines:
            c0, c1, c2, c3 = board[i0], board[i1], board[i2], board[i3]
            if (c0 == p_val) + (c1 == p_val) + (c2 == p_val) + (c3 == p_val) == 3:
                if c0 == 0:
                    return self._FLAT_TO_COORD[i0]
                if c1 == 0:
                    return self._FLAT_TO_COORD[i1]
                if c2 == 0:
                    return self._FLAT_TO_COORD[i2]
                if c3 == 0:
                    return self._FLAT_TO_COORD[i3]
        return None

    def find_blocking_move(
        self, game: CubicGame, player: Player
    ) -> Optional[Tuple[int, int, int]]:
        opponent = self._opponent_of(player)
        return self.find_winning_move(game, opponent)
