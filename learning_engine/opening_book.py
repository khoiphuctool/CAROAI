from typing import Optional, List, Tuple
import json
from database.db_manager import DatabaseManager
from search_engine.transposition_table import ZobristHash

class OpeningBook:
    """Opening Book - Database khai cuộc cho Caro"""
    
    def __init__(self, db_manager: DatabaseManager, board_size: int = 15):
        self.db_manager = db_manager
        self.board_size = board_size
        self.zobrist = ZobristHash(board_size)
        self.max_opening_moves = 20  # Số nước đầu tiên dùng opening book
        
    def get_opening_move(self, board, move_history: List[Tuple[int, int]]) -> Optional[Tuple[int, int]]:
        """Lấy nước đi từ opening book nếu có"""
        if len(move_history) >= self.max_opening_moves:
            return None
        
        # Tìm sequence trong database
        sequence = move_history
        opening = self.db_manager.get_opening(sequence)
        
        if opening:
            # Lấy nước đi tiếp theo từ sequence
            if len(move_history) < len(json.loads(opening['sequence'])):
                full_sequence = json.loads(opening['sequence'])
                next_move = full_sequence[len(move_history)]
                return next_move
        
        return None
    
    def add_opening(self, board, move_history: List[Tuple[int, int]], result: str = None):
        """Thêm khai cuộc mới vào database"""
        if len(move_history) == 0:
            return
        
        sequence = move_history
        move_count = len(move_history)
        
        self.db_manager.save_opening(sequence, move_count, result)
    
    def update_opening_result(self, move_history: List[Tuple[int, int]], result: str):
        """Cập nhật kết quả cho khai cuộc"""
        self.add_opening(None, move_history, result)
    
    def get_best_openings(self, limit: int = 10) -> List[dict]:
        """Lấy các khai cuộc tốt nhất"""
        return self.db_manager.get_best_openings(limit)
    
    def is_in_opening_phase(self, move_history: List[Tuple[int, int]]) -> bool:
        """Kiểm tra xem có còn trong giai đoạn khai cuộc không"""
        return len(move_history) < self.max_opening_moves
    
    def get_opening_statistics(self) -> dict:
        """Lấy thống kê về opening book"""
        best_openings = self.get_best_openings(5)
        
        stats = {
            'total_openings': len(best_openings),
            'best_sequences': []
        }
        
        for opening in best_openings:
            sequence = json.loads(opening['sequence'])
            stats['best_sequences'].append({
                'sequence': sequence,
                'win_rate': opening['win_rate'],
                'usage_count': opening['usage_count']
            })
        
        return stats
    
    def clear(self):
        """Xóa opening book (không xóa database, chỉ reset cache nếu có)"""
        pass


class OpeningGenerator:
    """Generator khai cuộc cơ bản cho Caro"""
    
    def __init__(self, board_size: int = 15):
        self.board_size = board_size
        self.center = board_size // 2
        
        # Các khai cuộc phổ biến
        self.common_openings = [
            # Center opening
            [(self.center, self.center)],
            
            # Near center openings
            [(self.center - 1, self.center - 1)],
            [(self.center - 1, self.center)],
            [(self.center, self.center - 1)],
            [(self.center + 1, self.center)],
            [(self.center, self.center + 1)],
        ]
    
    def get_suggested_opening(self, board) -> Optional[Tuple[int, int]]:
        """Gợi ý nước khai cuộc"""
        # Nếu bàn cờ trống, đánh trung tâm
        if not board.get_occupied_cells():
            return (self.center, self.center)
        
        # Nếu đã có 1 quân, đánh gần trung tâm
        occupied = board.get_occupied_cells()
        if len(occupied) == 1:
            row, col = occupied[0]
            # Đánh đối xứng qua trung tâm
            new_row = self.board_size - 1 - row
            new_col = self.board_size - 1 - col
            if board.is_valid_move(new_row, new_col):
                return (new_row, new_col)
        
        return None
    
    def is_opening_move(self, board, row: int, col: int) -> bool:
        """Kiểm tra xem có phải nước khai cuộc không"""
        occupied = board.get_occupied_cells()
        
        # Nước đầu tiên
        if len(occupied) == 0:
            return True
        
        # Nước thứ 2-5 gần trung tâm
        if len(occupied) < 5:
            center_distance = abs(row - self.center) + abs(col - self.center)
            return center_distance <= 3
        
        return False
