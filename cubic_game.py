
import numpy as np
from typing import List, Tuple, Optional
from enum import Enum


class Player(Enum):
    EMPTY = 0
    HUMAN = 1
    AI = 2


class CubicGame:
    
    def __init__(self):
        self.board = np.zeros((4, 4, 4), dtype=int)
        self.current_player = Player.HUMAN
        self.move_history = []
        
    def reset(self):
        self.board = np.zeros((4, 4, 4), dtype=int)
        self.current_player = Player.HUMAN
        self.move_history = []
        
    def make_move(self, x: int, y: int, z: int, player: Player) -> bool:

        if not self.is_valid_move(x, y, z):
            return False
            
        self.board[x, y, z] = player.value
        self.move_history.append((x, y, z, player))
        return True
        
    def undo_move(self, x: int, y: int, z: int):
        self.board[x, y, z] = Player.EMPTY.value
        if self.move_history and self.move_history[-1][:3] == (x, y, z):
            self.move_history.pop()
        
    def is_valid_move(self, x: int, y: int, z: int) -> bool:
        if not (0 <= x < 4 and 0 <= y < 4 and 0 <= z < 4):
            return False
        return self.board[x, y, z] == Player.EMPTY.value
        
    def get_available_moves(self) -> List[Tuple[int, int, int]]:
        moves = []
        for x in range(4):
            for y in range(4):
                for z in range(4):
                    if self.board[x, y, z] == Player.EMPTY.value:
                        moves.append((x, y, z))
        return moves
        
    def check_winner(self) -> Optional[Player]:

        winner = self._check_straight_lines()
        if winner:
            return winner
            
        winner = self._check_diagonal_planes()
        if winner:
            return winner
            
        winner = self._check_space_diagonals()
        if winner:
            return winner
            
        return None
        
    def _check_line(self, positions: List[Tuple[int, int, int]]) -> Optional[Player]:
        values = [self.board[x, y, z] for x, y, z in positions]
        
        if all(v == Player.HUMAN.value for v in values):
            return Player.HUMAN
        elif all(v == Player.AI.value for v in values):
            return Player.AI
        return None
        
    def _check_straight_lines(self) -> Optional[Player]:
        for y in range(4):
            for z in range(4):
                line = [(x, y, z) for x in range(4)]
                winner = self._check_line(line)
                if winner:
                    return winner
                    
        for x in range(4):
            for z in range(4):
                line = [(x, y, z) for y in range(4)]
                winner = self._check_line(line)
                if winner:
                    return winner
                    
        for x in range(4):
            for y in range(4):
                line = [(x, y, z) for z in range(4)]
                winner = self._check_line(line)
                if winner:
                    return winner
                    
        return None
        
    def _check_diagonal_planes(self) -> Optional[Player]:
        for z in range(4):
            line = [(i, i, z) for i in range(4)]
            winner = self._check_line(line)
            if winner:
                return winner
            line = [(i, 3-i, z) for i in range(4)]
            winner = self._check_line(line)
            if winner:
                return winner
                
        for y in range(4):
            line = [(i, y, i) for i in range(4)]
            winner = self._check_line(line)
            if winner:
                return winner
            line = [(i, y, 3-i) for i in range(4)]
            winner = self._check_line(line)
            if winner:
                return winner
                
        for x in range(4):
            line = [(x, i, i) for i in range(4)]
            winner = self._check_line(line)
            if winner:
                return winner
            line = [(x, i, 3-i) for i in range(4)]
            winner = self._check_line(line)
            if winner:
                return winner
                
        return None
        
    def _check_space_diagonals(self) -> Optional[Player]:
        line = [(i, i, i) for i in range(4)]
        winner = self._check_line(line)
        if winner:
            return winner
            
        line = [(i, i, 3-i) for i in range(4)]
        winner = self._check_line(line)
        if winner:
            return winner
            
        line = [(i, 3-i, i) for i in range(4)]
        winner = self._check_line(line)
        if winner:
            return winner
            
        line = [(i, 3-i, 3-i) for i in range(4)]
        winner = self._check_line(line)
        if winner:
            return winner
            
        return None
        
    def is_board_full(self) -> bool:
        return not np.any(self.board == Player.EMPTY.value)
        
    def is_game_over(self) -> bool:
        return self.check_winner() is not None or self.is_board_full()
        
    def get_board_copy(self) -> np.ndarray:
        return self.board.copy()
        
    def get_state_hash(self) -> int:
        return hash(self.board.tobytes())
