from enum import Enum
from typing import Tuple, Optional
from game_engine.board import Board, Player
from .evaluator import EvaluationEngine

class PersonalityType(Enum):
    AGGRESSIVE = "aggressive"  # Luôn tìm cơ hội tấn công
    DEFENSIVE = "defensive"    # Ưu tiên phòng thủ
    BALANCED = "balanced"      # Cân bằng
    TRICKSTER = "trickster"    # Thích đặt bẫy
    HUMAN_LIKE = "human_like"  # Đôi khi chọn nước mạnh thứ hai
    CHAMPION = "champion"      # Luôn chọn nước tối ưu

class AIPersonality:
    """AI Personality - Điều chỉnh phong cách chơi của AI"""
    
    def __init__(self, evaluator: EvaluationEngine, personality: PersonalityType = PersonalityType.BALANCED):
        self.evaluator = evaluator
        self.personality = personality
        
        # Personality weights
        self.weights = self._get_personality_weights()
    
    def _get_personality_weights(self) -> dict:
        """Lấy trọng số cho từng personality"""
        weights = {
            PersonalityType.AGGRESSIVE: {
                'attack_bonus': 2.0,
                'defense_bonus': 0.5,
                'threat_bonus': 1.5,
                'position_bonus': 0.8,
                'randomness': 0.0
            },
            PersonalityType.DEFENSIVE: {
                'attack_bonus': 0.5,
                'defense_bonus': 2.0,
                'threat_bonus': 0.8,
                'position_bonus': 1.2,
                'randomness': 0.0
            },
            PersonalityType.BALANCED: {
                'attack_bonus': 1.0,
                'defense_bonus': 1.0,
                'threat_bonus': 1.0,
                'position_bonus': 1.0,
                'randomness': 0.0
            },
            PersonalityType.TRICKSTER: {
                'attack_bonus': 1.2,
                'defense_bonus': 0.8,
                'threat_bonus': 2.0,  # Bonus cho double threats, forks
                'position_bonus': 0.7,
                'randomness': 0.1
            },
            PersonalityType.HUMAN_LIKE: {
                'attack_bonus': 1.0,
                'defense_bonus': 1.0,
                'threat_bonus': 1.0,
                'position_bonus': 1.0,
                'randomness': 0.3  # 30% chọn nước không tối ưu
            },
            PersonalityType.CHAMPION: {
                'attack_bonus': 1.0,
                'defense_bonus': 1.0,
                'threat_bonus': 1.0,
                'position_bonus': 1.0,
                'randomness': 0.0
            }
        }
        return weights[self.personality]
    
    def set_personality(self, personality: PersonalityType):
        """Thay đổi personality"""
        self.personality = personality
        self.weights = self._get_personality_weights()
    
    def evaluate_with_personality(self, board: Board, player: Player) -> float:
        """Đánh giá bàn cờ với personality"""
        base_score = self.evaluator.evaluate(board, player)
        
        # Áp dụng personality weights
        adjusted_score = base_score
        
        # Tính toán các thành phần riêng biệt
        attack_score = self._calculate_attack_score(board, player)
        defense_score = self._calculate_defense_score(board, player)
        threat_score = self._calculate_threat_score(board, player)
        position_score = self._calculate_position_score(board, player)
        
        # Combine với weights
        adjusted_score = (
            attack_score * self.weights['attack_bonus'] +
            defense_score * self.weights['defense_bonus'] +
            threat_score * self.weights['threat_bonus'] +
            position_score * self.weights['position_bonus']
        )
        
        return adjusted_score
    
    def _calculate_attack_score(self, board: Board, player: Player) -> float:
        """Tính điểm tấn công"""
        # Đếm các patterns tấn công
        from .patterns import PatternMatcher, PatternType
        
        pattern_matcher = PatternMatcher()
        patterns = pattern_matcher.find_patterns(board, player)
        
        attack_score = 0.0
        for pattern_type, _ in patterns:
            if pattern_type in [PatternType.LIVE_FOUR, PatternType.LIVE_THREE, PatternType.LIVE_TWO]:
                attack_score += pattern_matcher.get_pattern_score(pattern_type)
        
        return attack_score
    
    def _calculate_defense_score(self, board: Board, player: Player) -> float:
        """Tính điểm phòng thủ"""
        opponent = Player.O if player == Player.X else Player.X
        
        # Đếm các patterns của đối thủ cần chặn
        from .patterns import PatternMatcher, PatternType
        
        pattern_matcher = PatternMatcher()
        opponent_patterns = pattern_matcher.find_patterns(board, opponent)
        
        defense_score = 0.0
        for pattern_type, _ in opponent_patterns:
            if pattern_type in [PatternType.LIVE_FOUR, PatternType.LIVE_THREE]:
                defense_score += pattern_matcher.get_pattern_score(pattern_type) * 0.8
        
        return defense_score
    
    def _calculate_threat_score(self, board: Board, player: Player) -> float:
        """Tính điểm threat (double threats, forks)"""
        from .patterns import PatternMatcher, PatternType
        
        pattern_matcher = PatternMatcher()
        patterns = pattern_matcher.find_patterns(board, player)
        
        threat_score = 0.0
        
        # Đếm số lượng threats
        live_four_count = sum(1 for p, _ in patterns if p == PatternType.LIVE_FOUR)
        live_three_count = sum(1 for p, _ in patterns if p == PatternType.LIVE_THREE)
        
        # Double four
        if live_four_count >= 2:
            threat_score += 50000
        
        # Double three
        if live_three_count >= 2:
            threat_score += 5000
        
        # Fork (một quân tạo nhiều threats)
        threat_positions = {}
        for pattern_type, pos in patterns:
            if pos not in threat_positions:
                threat_positions[pos] = []
            threat_positions[pos].append(pattern_type)
        
        for pos, patterns_at_pos in threat_positions.items():
            if len(patterns_at_pos) >= 2:
                threat_score += 1000
        
        return threat_score
    
    def _calculate_position_score(self, board: Board, player: Player) -> float:
        """Tính điểm vị trí"""
        return self.evaluator._evaluate_positions(board, player)
    
    def select_move_with_personality(self, board: Board, player: Player, 
                                   candidate_moves: list) -> Optional[Tuple[int, int]]:
        """Chọn nước đi với personality"""
        if not candidate_moves:
            return None
        
        # Đánh giá từng nước đi
        scored_moves = []
        for row, col in candidate_moves:
            temp_board = board.clone()
            temp_board.make_move(row, col, player)
            score = self.evaluate_with_personality(temp_board, player)
            scored_moves.append((score, row, col))
        
        # Sắp xếp theo điểm
        scored_moves.sort(reverse=True, key=lambda x: x[0])
        
        # Áp dụng randomness cho human-like personality
        if self.weights['randomness'] > 0:
            import random
            if random.random() < self.weights['randomness']:
                # Chọn ngẫu nhiên từ top 3
                top_moves = scored_moves[:min(3, len(scored_moves))]
                _, row, col = random.choice(top_moves)
                return (row, col)
        
        # Champion luôn chọn nước tốt nhất
        if self.personality == PersonalityType.CHAMPION:
            _, row, col = scored_moves[0]
            return (row, col)
        
        # Các personality khác chọn nước tốt nhất
        _, row, col = scored_moves[0]
        return (row, col)
    
    def get_personality_description(self) -> str:
        """Lấy mô tả personality"""
        descriptions = {
            PersonalityType.AGGRESSIVE: "Aggressive - Luôn tìm cơ hội tấn công mạnh mẽ",
            PersonalityType.DEFENSIVE: "Defensive - Ưu tiên phòng thủ và chặn đối thủ",
            PersonalityType.BALANCED: "Balanced - Cân bằng giữa tấn công và phòng thủ",
            PersonalityType.TRICKSTER: "Trickster - Thích đặt bẫy và tạo double threats",
            PersonalityType.HUMAN_LIKE: "Human-like - Đôi khi chọn nước không tối ưu để giống người",
            PersonalityType.CHAMPION: "Champion - Luôn chọn nước đi tối ưu"
        }
        return descriptions[self.personality]
    
    def get_personality_stats(self) -> dict:
        """Lấy thống kê personality hiện tại"""
        return {
            'personality': self.personality.value,
            'description': self.get_personality_description(),
            'weights': self.weights
        }
