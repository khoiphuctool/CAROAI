from typing import List, Tuple
from enum import Enum

class PatternType(Enum):
    FIVE = "five"  # XXXXX
    LIVE_FOUR = "live_four"  # _XXXX_
    DEAD_FOUR = "dead_four"  # XXXX_ hoặc _XXXX
    LIVE_THREE = "live_three"  # _XXX_
    DEAD_THREE = "dead_three"  # XXX_ hoặc _XXX
    LIVE_TWO = "live_two"  # _XX_
    DEAD_TWO = "dead_two"  # XX_ hoặc _XX
    LIVE_ONE = "live_one"  # _X_
    DEAD_ONE = "dead_one"  # X_ hoặc _X

class Pattern:
    def __init__(self, pattern_type: PatternType, score: float, description: str):
        self.pattern_type = pattern_type
        self.score = score
        self.description = description

# Pattern scores - có thể điều chỉnh
PATTERN_SCORES = {
    PatternType.FIVE: 100000,
    PatternType.LIVE_FOUR: 10000,
    PatternType.DEAD_FOUR: 1000,
    PatternType.LIVE_THREE: 1000,
    PatternType.DEAD_THREE: 100,
    PatternType.LIVE_TWO: 100,
    PatternType.DEAD_TWO: 10,
    PatternType.LIVE_ONE: 10,
    PatternType.DEAD_ONE: 1
}

class PatternMatcher:
    """Pattern matching cho Caro"""
    
    def __init__(self):
        self.directions = [
            (0, 1),   # Ngang
            (1, 0),   # Dọc
            (1, 1),   # Chéo chính
            (1, -1)   # Chéo phụ
        ]
    
    def find_patterns(self, board, player) -> List[Tuple[PatternType, Tuple[int, int]]]:
        """Tìm tất cả patterns trên bàn cờ cho player"""
        patterns = []
        
        for row in range(board.size):
            for col in range(board.size):
                if board.get_cell(row, col) == player:
                    for dr, dc in self.directions:
                        pattern = self._check_pattern_at(board, row, col, dr, dc, player)
                        if pattern:
                            patterns.append((pattern, (row, col)))
        
        return patterns
    
    def _check_pattern_at(self, board, row: int, col: int, dr: int, dc: int, player) -> PatternType:
        """Kiểm tra pattern tại vị trí theo hướng"""
        # Đếm quân liên tiếp
        count = 1
        
        # Kiểm tra hướng dương
        r, c = row + dr, col + dc
        while 0 <= r < board.size and 0 <= c < board.size and board.get_cell(r, c) == player:
            count += 1
            r += dr
            c += dc
        
        # Kiểm tra hướng âm
        r, c = row - dr, col - dc
        while 0 <= r < board.size and 0 <= c < board.size and board.get_cell(r, c) == player:
            count += 1
            r -= dr
            c -= dc
        
        if count >= 5:
            return PatternType.FIVE
        
        # Kiểm tra xem có bị chặn không
        # Lấy vị trí đầu và cuối của chuỗi
        r, c = row, col
        while 0 <= r - dr < board.size and 0 <= c - dc < board.size and board.get_cell(r - dr, c - dc) == player:
            r -= dr
            c -= dc
        
        start_r, start_c = r, c
        
        r, c = row, col
        while 0 <= r + dr < board.size and 0 <= c + dc < board.size and board.get_cell(r + dr, c + dc) == player:
            r += dr
            c += dc
        
        end_r, end_c = r, c
        
        # Kiểm tra ô trước và sau
        blocked_start = not (0 <= start_r - dr < board.size and 0 <= start_c - dc < board.size and 
                           board.get_cell(start_r - dr, start_c - dc) == 0)
        blocked_end = not (0 <= end_r + dr < board.size and 0 <= end_c + dc < board.size and 
                         board.get_cell(end_r + dr, end_c + dc) == 0)
        
        if count == 4:
            if not blocked_start and not blocked_end:
                return PatternType.LIVE_FOUR
            else:
                return PatternType.DEAD_FOUR
        elif count == 3:
            if not blocked_start and not blocked_end:
                return PatternType.LIVE_THREE
            else:
                return PatternType.DEAD_THREE
        elif count == 2:
            if not blocked_start and not blocked_end:
                return PatternType.LIVE_TWO
            else:
                return PatternType.DEAD_TWO
        elif count == 1:
            if not blocked_start and not blocked_end:
                return PatternType.LIVE_ONE
            else:
                return PatternType.DEAD_ONE
        
        return None
    
    def get_pattern_score(self, pattern_type: PatternType) -> float:
        """Lấy score của pattern"""
        return PATTERN_SCORES.get(pattern_type, 0)
