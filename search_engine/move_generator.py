from typing import List, Tuple, Set
from game_engine.board import Board, Player

class CandidateMoveGenerator:
    """Generator các nước đi candidate - giảm từ 225 ô xuống 7-12 ô"""
    
    def __init__(self, board: Board):
        self.board = board
        self.distance = 2  # Khoảng cách tìm kiếm lân cận
        
    def generate_candidates(self) -> List[Tuple[int, int]]:
        """Tạo danh sách các nước đi candidate"""
        occupied = self.board.get_occupied_cells()
        
        # Nếu bàn cờ trống, trả về ô trung tâm
        if not occupied:
            center = self.board.size // 2
            return [(center, center)]
        
        candidates = set()
        
        # Tìm các ô trống gần quân đã có
        for row, col in occupied:
            neighbors = self.board.get_neighbors(row, col, self.distance)
            for nr, nc in neighbors:
                if self.board.is_valid_move(nr, nc):
                    candidates.add((nr, nc))
        
        # Nếu không có candidate, trả về tất cả ô trống
        if not candidates:
            return self.board.get_empty_cells()
        
        return list(candidates)
    
    def generate_ordered_candidates(self, player: Player) -> List[Tuple[int, int]]:
        """Tạo danh sách candidate đã được sắp xếp theo độ ưu tiên"""
        candidates = self.generate_candidates()
        
        # Đánh giá từng candidate
        scored_candidates = []
        for row, col in candidates:
            score = self._evaluate_candidate(row, col, player)
            scored_candidates.append((score, row, col))
        
        # Sắp xếp theo điểm giảm dần
        scored_candidates.sort(reverse=True, key=lambda x: x[0])
        
        return [(row, col) for _, row, col in scored_candidates]
    
    def _evaluate_candidate(self, row: int, col: int, player: Player) -> float:
        """Đánh giá độ tốt của một nước đi candidate"""
        score = 0.0
        
        # Kiểm tra xem nước này có tạo threat không
        temp_board = self.board.clone()
        temp_board.make_move(row, col, player)
        
        if temp_board.check_win(row, col, player):
            score += 1000  # Nước thắng
        
        # Kiểm tra xem nước này có chặn threat của đối thủ không
        opponent = Player.O if player == Player.X else Player.X
        temp_board2 = self.board.clone()
        temp_board2.make_move(row, col, opponent)
        
        if temp_board2.check_win(row, col, opponent):
            score += 900  # Chặn thắng
        
        # Đánh giá vị trí (gần trung tâm tốt hơn)
        center = self.board.size // 2
        distance_to_center = abs(row - center) + abs(col - center)
        score += (self.board.size - distance_to_center) * 0.1
        
        # Đánh giá số lượng quân lân cận
        neighbors = self.board.get_neighbors(row, col, 1)
        friendly_count = 0
        enemy_count = 0
        
        for nr, nc in neighbors:
            cell = self.board.get_cell(nr, nc)
            if cell == player:
                friendly_count += 1
            elif cell == opponent:
                enemy_count += 1
        
        score += friendly_count * 0.5
        score += enemy_count * 0.3
        
        return score

class MoveOrdering:
    """Sắp xếp nước đi với Killer Move và History Heuristic"""
    
    def __init__(self):
        self.killer_moves = {}  # depth -> list of killer moves
        self.history_table = {}  # (row, col) -> score
        self.max_killers = 2
        
    def get_killer_moves(self, depth: int) -> List[Tuple[int, int]]:
        """Lấy killer moves tại độ sâu"""
        return self.killer_moves.get(depth, [])
    
    def add_killer_move(self, depth: int, move: Tuple[int, int]):
        """Thêm killer move"""
        if depth not in self.killer_moves:
            self.killer_moves[depth] = []
        
        killers = self.killer_moves[depth]
        
        # Nếu move đã có, đưa lên đầu
        if move in killers:
            killers.remove(move)
        
        killers.insert(0, move)
        
        # Giới hạn số lượng killers
        if len(killers) > self.max_killers:
            killers.pop()
    
    def get_history_score(self, move: Tuple[int, int]) -> int:
        """Lấy history score của nước đi"""
        return self.history_table.get(move, 0)
    
    def update_history(self, move: Tuple[int, int], depth: int):
        """Cập nhật history score"""
        score = self.history_table.get(move, 0)
        score += depth * depth
        self.history_table[move] = score
    
    def order_moves(self, moves: List[Tuple[int, int]], depth: int, 
                    best_move: Tuple[int, int] = None) -> List[Tuple[int, int]]:
        """Sắp xếp nước đi theo độ ưu tiên"""
        scored_moves = []
        
        for move in moves:
            score = 0
            
            # Ưu tiên best move từ iteration trước
            if move == best_move:
                score += 10000
            
            # Ưu tiên killer moves
            killers = self.get_killer_moves(depth)
            if move in killers:
                score += 5000
            
            # History heuristic
            score += self.get_history_score(move)
            
            scored_moves.append((score, move))
        
        # Sắp xếp theo điểm giảm dần
        scored_moves.sort(reverse=True, key=lambda x: x[0])
        
        return [move for _, move in scored_moves]
    
    def clear(self):
        """Xóa history"""
        self.killer_moves = {}
        self.history_table = {}
