from typing import Tuple, Optional
from game_engine.board import Board, Player
from .evaluator import EvaluationEngine

class AICoach:
    """AI Coach - Chấm nước đi của người chơi từ A+ đến F"""
    
    def __init__(self, evaluator: EvaluationEngine):
        self.evaluator = evaluator
    
    def grade_move(self, board: Board, row: int, col: int, player: Player) -> Tuple[str, float, str]:
        """
        Chấm nước đi của người chơi
        
        Returns:
            (grade, score_diff, explanation)
            grade: A+, A, B, C, D, F
            score_diff: Điểm số so với nước đi tối ưu
            explanation: Giải thích
        """
        # Clone board và thực hiện move
        temp_board = board.clone()
        temp_board.make_move(row, col, player)
        
        # Đánh giá nước đi đã chọn
        selected_score = self.evaluator.evaluate(temp_board, player)
        
        # Tìm nước đi tối ưu
        best_move, best_score = self._find_best_move(board, player)
        
        if best_move is None:
            return ("A+", 0.0, "Không có nước đi tốt hơn")
        
        # Tính độ lệch điểm
        score_diff = best_score - selected_score
        
        # Chấm grade dựa trên độ lệch
        grade = self._calculate_grade(score_diff)
        
        # Tạo giải thích
        explanation = self._create_explanation(row, col, best_move, score_diff, grade)
        
        return (grade, score_diff, explanation)
    
    def _find_best_move(self, board: Board, player: Player) -> Tuple[Optional[Tuple[int, int]], float]:
        """Tìm nước đi tốt nhất (simplified version)"""
        best_move = None
        best_score = float('-inf')
        
        # Chỉ xét các ô gần quân đã có để tối ưu
        occupied = board.get_occupied_cells()
        if not occupied:
            # Bàn cờ trống, đánh trung tâm
            center = board.size // 2
            return ((center, center), 0.0)
        
        # Tìm các ô candidate
        candidates = set()
        for r, c in occupied:
            for dr in range(-2, 3):
                for dc in range(-2, 3):
                    if dr == 0 and dc == 0:
                        continue
                    nr, nc = r + dr, c + dc
                    if board.is_valid_move(nr, nc):
                        candidates.add((nr, nc))
        
        if not candidates:
            candidates = board.get_empty_cells()
        
        # Đánh giá từng candidate
        for r, c in candidates:
            temp_board = board.clone()
            temp_board.make_move(r, c, player)
            score = self.evaluator.evaluate(temp_board, player)
            
            if score > best_score:
                best_score = score
                best_move = (r, c)
        
        return (best_move, best_score)
    
    def _calculate_grade(self, score_diff: float) -> str:
        """Tính grade dựa trên độ lệch điểm"""
        if score_diff <= 0:
            return "A+"
        elif score_diff <= 10:
            return "A"
        elif score_diff <= 25:
            return "B"
        elif score_diff <= 50:
            return "C"
        elif score_diff <= 100:
            return "D"
        else:
            return "F"
    
    def _create_explanation(self, row: int, col: int, best_move: Tuple[int, int], 
                          score_diff: float, grade: str) -> str:
        """Tạo giải thích cho nước đi"""
        explanation = f"Nước đi ({row}, {col}) được chấm: {grade}"
        
        if score_diff > 0:
            explanation += f"\nSai số: -{score_diff:.2f} điểm"
            explanation += f"\nNước tối ưu: ({best_move[0]}, {best_move[1]})"
            
            if grade in ["D", "F"]:
                explanation += "\nKhuyến nghị: Nên xem xét kỹ các nước đi tạo threat hoặc chặn đối thủ"
            elif grade == "C":
                explanation += "\nKhuyến nghị: Nước đi ổn định nhưng có thể tốt hơn"
            elif grade in ["A", "B"]:
                explanation += "\nKhuyến nghị: Nước đi tốt, tiếp tục phát triển thế cờ"
        else:
            explanation += "\nNước đi tối ưu! Tuyệt vời."
        
        return explanation
    
    def get_move_suggestion(self, board: Board, player: Player) -> Tuple[Tuple[int, int], str]:
        """
        Gợi ý nước đi tốt nhất
        
        Returns:
            (move, explanation)
        """
        best_move, _ = self._find_best_move(board, player)
        
        if best_move is None:
            return ((0, 0), "Không có gợi ý")
        
        explanation = self.evaluator.get_move_explanation(board, best_move[0], best_move[1], player)
        
        return (best_move, explanation)
    
    def analyze_position(self, board: Board, player: Player) -> dict:
        """
        Phân tích vị trí hiện tại
        
        Returns:
            dict với thông tin về vị trí
        """
        evaluation = self.evaluator.evaluate(board, player)
        
        # Đếm số quân
        player_count = 0
        opponent_count = 0
        opponent = Player.O if player == Player.X else Player.X
        
        for row in range(board.size):
            for col in range(board.size):
                cell = board.get_cell(row, col)
                if cell == player:
                    player_count += 1
                elif cell == opponent:
                    opponent_count += 1
        
        # Đánh giá thế cờ
        if evaluation > 1000:
            position_assessment = "Thế thắng rất lớn"
        elif evaluation > 500:
            position_assessment = "Thế thắng tốt"
        elif evaluation > 100:
            position_assessment = "Ưu thế nhẹ"
        elif evaluation > -100:
            position_assessment = "Thế cờ cân bằng"
        elif evaluation > -500:
            position_assessment = "Thế hơi bất lợi"
        elif evaluation > -1000:
            position_assessment = "Thế bất lợi"
        else:
            position_assessment = "Thế nguy hiểm"
        
        return {
            'evaluation': evaluation,
            'player_pieces': player_count,
            'opponent_pieces': opponent_count,
            'position_assessment': position_assessment,
            'suggested_move': self.get_move_suggestion(board, player)
        }
