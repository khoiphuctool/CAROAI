from typing import Optional, Tuple
from dataclasses import dataclass
import random

@dataclass
class TTEntry:
    """Entry trong Transposition Table"""
    key: int
    score: float
    depth: int
    flag: str  # 'exact', 'lower', 'upper'
    best_move: Optional[Tuple[int, int]]

class TranspositionTable:
    def __init__(self, size_mb: int = 64):
        """Khởi tạo Transposition Table với kích thước nhất định"""
        self.size = (size_mb * 1024 * 1024) // 32  # Mỗi entry khoảng 32 bytes
        self.table = [None] * self.size
        self.hits = 0
        self.misses = 0
        
    def store(self, key: int, score: float, depth: int, flag: str, 
              best_move: Optional[Tuple[int, int]] = None):
        """Lưu entry vào table"""
        index = key % self.size
        self.table[index] = TTEntry(key, score, depth, flag, best_move)
    
    def lookup(self, key: int, depth: int, alpha: float, beta: float) -> Optional[Tuple[float, Optional[Tuple[int, int]]]]:
        """Tìm entry trong table"""
        index = key % self.size
        entry = self.table[index]
        
        if entry is None or entry.key != key:
            self.misses += 1
            return None
        
        if entry.depth < depth:
            self.misses += 1
            return None
        
        self.hits += 1
        
        if entry.flag == 'exact':
            return (entry.score, entry.best_move)
        elif entry.flag == 'lower' and entry.score >= beta:
            return (entry.score, entry.best_move)
        elif entry.flag == 'upper' and entry.score <= alpha:
            return (entry.score, entry.best_move)
        
        return None
    
    def get_hit_rate(self) -> float:
        """Lấy tỷ lệ hit"""
        total = self.hits + self.misses
        if total == 0:
            return 0.0
        return self.hits / total
    
    def clear(self):
        """Xóa table"""
        self.table = [None] * self.size
        self.hits = 0
        self.misses = 0

class ZobristHash:
    """Zobrist Hashing cho bàn cờ"""
    def __init__(self, board_size: int = 15):
        self.board_size = board_size
        self.random_numbers = self._generate_random_numbers()
        
    def _generate_random_numbers(self) -> list:
        """Tạo số random cho từng ô và từng player"""
        random_numbers = []
        for _ in range(self.board_size):
            row = []
            for _ in range(self.board_size):
                cell = []
                for _ in range(3):  # EMPTY, X, O
                    cell.append(random.getrandbits(64))
                row.append(cell)
            random_numbers.append(row)
        return random_numbers
    
    def compute_hash(self, board) -> int:
        """Tính hash cho bàn cờ"""
        h = 0
        for row in range(self.board_size):
            for col in range(self.board_size):
                cell_value = board.get_cell(row, col)
                player_index = cell_value.value
                h ^= self.random_numbers[row][col][player_index]
        return h
    
    def update_hash(self, hash_value: int, row: int, col: int, 
                    old_player: int, new_player: int) -> int:
        """Cập nhật hash khi thay đổi ô"""
        hash_value ^= self.random_numbers[row][col][old_player]
        hash_value ^= self.random_numbers[row][col][new_player]
        return hash_value
