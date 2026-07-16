from enum import Enum
from typing import List, Tuple, Optional
import copy

class Player(Enum):
    EMPTY = 0
    X = 1  # Người chơi
    O = 2  # AI

class GameState(Enum):
    PLAYING = 0
    X_WINS = 1
    O_WINS = 2
    DRAW = 3

class Board:
    def __init__(self, size: int = 15):
        self.size = size
        self.grid = [[Player.EMPTY for _ in range(size)] for _ in range(size)]
        self.move_history = []
        self.current_player = Player.X
        
    def reset(self):
        """Reset bàn cờ về trạng thái ban đầu"""
        self.grid = [[Player.EMPTY for _ in range(self.size)] for _ in range(self.size)]
        self.move_history = []
        self.current_player = Player.X
        
    def is_valid_move(self, row: int, col: int) -> bool:
        """Kiểm tra nước đi có hợp lệ không"""
        return 0 <= row < self.size and 0 <= col < self.size and self.grid[row][col] == Player.EMPTY
    
    def make_move(self, row: int, col: int, player: Optional[Player] = None) -> bool:
        """Thực hiện nước đi"""
        if player is None:
            player = self.current_player
            
        if not self.is_valid_move(row, col):
            return False
            
        self.grid[row][col] = player
        self.move_history.append((row, col, player))
        self.current_player = Player.O if player == Player.X else Player.X
        return True
    
    def undo_move(self) -> bool:
        """Hoàn tác nước đi cuối cùng"""
        if not self.move_history:
            return False
            
        row, col, player = self.move_history.pop()
        self.grid[row][col] = Player.EMPTY
        self.current_player = player
        return True
    
    def get_cell(self, row: int, col: int) -> Player:
        """Lấy giá trị ô tại vị trí"""
        if 0 <= row < self.size and 0 <= col < self.size:
            return self.grid[row][col]
        return Player.EMPTY
    
    def get_empty_cells(self) -> List[Tuple[int, int]]:
        """Lấy danh sách các ô trống"""
        empty = []
        for row in range(self.size):
            for col in range(self.size):
                if self.grid[row][col] == Player.EMPTY:
                    empty.append((row, col))
        return empty
    
    def check_win(self, row: int, col: int, player: Player) -> bool:
        """Kiểm tra người chơi có thắng không sau khi đánh tại (row, col)"""
        directions = [
            (0, 1),   # Ngang
            (1, 0),   # Dọc
            (1, 1),   # Chéo chính
            (1, -1)   # Chéo phụ
        ]
        
        for dr, dc in directions:
            count = 1  # Đếm quân vừa đánh
            
            # Kiểm tra theo hướng dương
            r, c = row + dr, col + dc
            while 0 <= r < self.size and 0 <= c < self.size and self.grid[r][c] == player:
                count += 1
                r += dr
                c += dc
            
            # Kiểm tra theo hướng âm
            r, c = row - dr, col - dc
            while 0 <= r < self.size and 0 <= c < self.size and self.grid[r][c] == player:
                count += 1
                r -= dr
                c -= dc
            
            if count >= 5:
                return True
                
        return False
    
    def check_game_state(self) -> GameState:
        """Kiểm tra trạng thái game"""
        if not self.move_history:
            return GameState.PLAYING
            
        last_row, last_col, last_player = self.move_history[-1]
        
        if self.check_win(last_row, last_col, last_player):
            return GameState.X_WINS if last_player == Player.X else GameState.O_WINS
            
        if len(self.move_history) == self.size * self.size:
            return GameState.DRAW
            
        return GameState.PLAYING
    
    def clone(self) -> 'Board':
        """Tạo bản sao của bàn cờ"""
        new_board = Board(self.size)
        new_board.grid = copy.deepcopy(self.grid)
        new_board.move_history = self.move_history.copy()
        new_board.current_player = self.current_player
        return new_board
    
    def get_neighbors(self, row: int, col: int, distance: int = 2) -> List[Tuple[int, int]]:
        """Lấy các ô lân cận trong khoảng cách nhất định"""
        neighbors = []
        for dr in range(-distance, distance + 1):
            for dc in range(-distance, distance + 1):
                if dr == 0 and dc == 0:
                    continue
                nr, nc = row + dr, col + dc
                if 0 <= nr < self.size and 0 <= nc < self.size:
                    neighbors.append((nr, nc))
        return neighbors
    
    def get_occupied_cells(self) -> List[Tuple[int, int]]:
        """Lấy danh sách các ô đã có quân"""
        occupied = []
        for row in range(self.size):
            for col in range(self.size):
                if self.grid[row][col] != Player.EMPTY:
                    occupied.append((row, col))
        return occupied
