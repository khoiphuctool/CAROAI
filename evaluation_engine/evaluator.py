from typing import List, Tuple, Dict
from game_engine.board import Board, Player
from .patterns import PatternMatcher, PatternType, PATTERN_SCORES

class EvaluationEngine:
    """Evaluation Engine với pattern matching và position scoring"""
    
    def __init__(self, board_size: int = 15):
        self.board_size = board_size
        self.pattern_matcher = PatternMatcher()
        
        # Position weights - trung tâm có giá trị cao hơn
        self.position_weights = self._init_position_weights()
        
        # Threat detection
        self.threat_multiplier = 2.0
        
    def _init_position_weights(self) -> List[List[float]]:
        """Khởi tạo trọng số vị trí"""
        weights = [[0.0 for _ in range(self.board_size)] for _ in range(self.board_size)]
        center = self.board_size // 2
        
        for row in range(self.board_size):
            for col in range(self.board_size):
                # Tính khoảng cách đến trung tâm
                distance = abs(row - center) + abs(col - center)
                max_distance = center * 2
                # Càng gần trung tâm càng có giá trị cao
                weights[row][col] = 1.0 - (distance / max_distance)
        
        return weights
    
    def evaluate(self, board: Board, player: Player) -> float:
        """Đánh giá bàn cờ từ góc nhìn của player"""
        opponent = Player.O if player == Player.X else Player.X
        
        # Pattern-based evaluation
        player_score = self._evaluate_patterns(board, player)
        opponent_score = self._evaluate_patterns(board, opponent)
        
        # Position-based evaluation
        player_position_score = self._evaluate_positions(board, player)
        opponent_position_score = self._evaluate_positions(board, opponent)
        
        # Threat detection
        threat_score = self._evaluate_threats(board, player)
        
        # Total score
        total_score = (player_score - opponent_score) * 10 + \
                     (player_position_score - opponent_position_score) + \
                     threat_score
        
        return total_score
    
    def _evaluate_patterns(self, board: Board, player: Player) -> float:
        """Đánh giá dựa trên patterns"""
        patterns = self.pattern_matcher.find_patterns(board, player)
        total_score = 0.0
        
        for pattern_type, _ in patterns:
            score = self.pattern_matcher.get_pattern_score(pattern_type)
            total_score += score
        
        return total_score
    
    def _evaluate_positions(self, board: Board, player: Player) -> float:
        """Đánh giá dựa trên vị trí"""
        total_score = 0.0
        
        for row in range(board.size):
            for col in range(board.size):
                if board.get_cell(row, col) == player:
                    total_score += self.position_weights[row][col]
        
        return total_score
    
    def _evaluate_threats(self, board: Board, player: Player) -> float:
        """Đánh giá threats - double threats, forks"""
        opponent = Player.O if player == Player.X else Player.X
        threat_score = 0.0
        
        # Tìm double threats
        player_patterns = self.pattern_matcher.find_patterns(board, player)
        live_four_count = sum(1 for p, _ in player_patterns if p == PatternType.LIVE_FOUR)
        live_three_count = sum(1 for p, _ in player_patterns if p == PatternType.LIVE_THREE)
        
        # Double four
        if live_four_count >= 2:
            threat_score += 50000
        
        # Double three
        if live_three_count >= 2:
            threat_score += 5000
        
        # Fork (một quân tạo nhiều threats)
        threat_positions = {}
        for pattern_type, pos in player_patterns:
            if pos not in threat_positions:
                threat_positions[pos] = []
            threat_positions[pos].append(pattern_type)
        
        for pos, patterns_at_pos in threat_positions.items():
            if len(patterns_at_pos) >= 2:
                threat_score += 1000
        
        return threat_score * self.threat_multiplier
    
    def evaluate_move(self, board: Board, row: int, col: int, player: Player) -> float:
        """Đánh giá một nước đi cụ thể"""
        # Clone board và thực hiện move
        temp_board = board.clone()
        temp_board.make_move(row, col, player)
        
        # Đánh giá sau khi move
        return self.evaluate(temp_board, player)
    
    def get_move_explanation(self, board: Board, row: int, col: int, player: Player) -> str:
        """Giải thích tại sao nước đi này tốt"""
        explanations = []
        
        # Clone board và thực hiện move
        temp_board = board.clone()
        temp_board.make_move(row, col, player)
        
        # Kiểm tra xem có thắng không
        if temp_board.check_win(row, col, player):
            explanations.append("Nước thắng - tạo 5 quân liên tiếp")
            return " | ".join(explanations)
        
        # Kiểm tra patterns tạo ra
        patterns = self.pattern_matcher.find_patterns(temp_board, player)
        for pattern_type, _ in patterns:
            if pattern_type == PatternType.LIVE_FOUR:
                explanations.append("Tạo Live Four - nguy cơ thắng cao")
            elif pattern_type == PatternType.DEAD_FOUR:
                explanations.append("Tạo Dead Four - có thể thành Live Four")
            elif pattern_type == PatternType.LIVE_THREE:
                explanations.append("Tạo Live Three - cơ hội tấn công")
        
        # Kiểm tra chặn đối thủ
        opponent = Player.O if player == Player.X else Player.X
        temp_board2 = board.clone()
        temp_board2.make_move(row, col, opponent)
        
        if temp_board2.check_win(row, col, opponent):
            explanations.append("Chặn thắng - ngăn đối thủ chiến thắng")
        
        # Kiểm tra vị trí
        center = board.size // 2
        distance = abs(row - center) + abs(col - center)
        if distance <= 2:
            explanations.append("Vị trí trung tâm - kiểm soát tốt")
        
        if not explanations:
            explanations.append("Nước đi phát triển - mở rộng thế cờ")
        
        return " | ".join(explanations)
    
    def get_heat_map(self, board: Board, player: Player) -> List[List[float]]:
        """Tạo heat map - độ giá trị của từng ô"""
        heat_map = [[0.0 for _ in range(board.size)] for _ in range(board.size)]
        
        for row in range(board.size):
            for col in range(board.size):
                if board.is_valid_move(row, col):
                    heat_map[row][col] = self.evaluate_move(board, row, col, player)
        
        return heat_map
