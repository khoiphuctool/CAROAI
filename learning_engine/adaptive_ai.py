from typing import Dict, List, Optional, Tuple
from game_engine.board import Board, Player
from database.db_manager import DatabaseManager
from datetime import datetime

class AdaptiveAI:
    """Adaptive AI - Học phong cách của từng người chơi và điều chỉnh chiến thuật"""
    
    def __init__(self, db_manager: DatabaseManager):
        self.db_manager = db_manager
        self.current_player_id = "default"
        self.player_stats = {}
        
    def set_player(self, player_id: str):
        """Set người chơi hiện tại"""
        self.current_player_id = player_id
        self._load_player_stats()
    
    def _load_player_stats(self):
        """Load thống kê của người chơi từ database"""
        profile = self.db_manager.get_player_profile(self.current_player_id)
        
        if profile:
            self.player_stats = {
                'style': profile.get('style', 'balanced'),
                'preferences': profile.get('preferences', {}),
                'games_played': profile.get('games_played', 0),
                'last_played': profile.get('last_played', None)
            }
        else:
            # Create new profile
            self.player_stats = {
                'style': 'balanced',
                'preferences': {},
                'games_played': 0,
                'last_played': None
            }
            self.db_manager.save_player_profile(self.current_player_id, 'balanced', {})
    
    def analyze_player_style(self, board: Board, move_history: List[Tuple[int, int, Player]]) -> Dict:
        """Phân tích phong cách chơi của người chơi từ move history"""
        if len(move_history) < 5:
            return {'style': 'balanced', 'confidence': 0.0}
        
        # Phân tích các đặc điểm:
        # 1. Thích đánh biên hay trung tâm
        # 2. Tấn công hay phòng thủ
        # 3. Hay tạo double threat không
        # 4. Thường bỏ qua nước phản công không
        
        center = board.size // 2
        edge_moves = 0
        center_moves = 0
        total_moves = 0
        
        attack_moves = 0
        defense_moves = 0
        
        for row, col, player in move_history:
            if player == Player.X:  # Chỉ phân tích người chơi
                total_moves += 1
                
                # Kiểm tra vị trí
                distance_to_center = abs(row - center) + abs(col - center)
                if distance_to_center >= 6:
                    edge_moves += 1
                elif distance_to_center <= 2:
                    center_moves += 1
        
        if total_moves == 0:
            return {'style': 'balanced', 'confidence': 0.0}
        
        # Tính toán style
        edge_ratio = edge_moves / total_moves
        center_ratio = center_moves / total_moves
        
        style = 'balanced'
        confidence = 0.0
        
        if edge_ratio > 0.4:
            style = 'edge_focused'
            confidence = edge_ratio
        elif center_ratio > 0.5:
            style = 'center_focused'
            confidence = center_ratio
        
        # Cập nhật preferences
        preferences = {
            'edge_ratio': edge_ratio,
            'center_ratio': center_ratio,
            'total_moves_analyzed': total_moves
        }
        
        return {
            'style': style,
            'confidence': confidence,
            'preferences': preferences
        }
    
    def update_player_stats(self, board: Board, move_history: List[Tuple[int, int, Player]], result: str):
        """Cập nhật thống kê người chơi sau mỗi trận"""
        # Phân tích phong cách
        style_analysis = self.analyze_player_style(board, move_history)
        
        # Cập nhật profile
        if style_analysis['confidence'] > 0.3:
            new_style = style_analysis['style']
        else:
            new_style = self.player_stats['style']
        
        # Merge preferences
        current_preferences = self.player_stats.get('preferences', {})
        new_preferences = style_analysis.get('preferences', {})
        
        # Update preferences với weighted average
        for key, value in new_preferences.items():
            if key in current_preferences:
                # Weighted average (giữ 70% cũ, 30% mới)
                current_preferences[key] = current_preferences[key] * 0.7 + value * 0.3
            else:
                current_preferences[key] = value
        
        # Save to database
        self.db_manager.save_player_profile(
            self.current_player_id,
            new_style,
            current_preferences
        )
        
        # Update local stats
        self.player_stats = {
            'style': new_style,
            'preferences': current_preferences,
            'games_played': self.player_stats['games_played'] + 1,
            'last_played': datetime.now().isoformat()
        }
        
        self.db_manager.update_player_games(self.current_player_id)
    
    def get_adaptive_strategy(self) -> Dict:
        """Lấy chiến thuật thích nghi cho người chơi hiện tại"""
        player_style = self.player_stats.get('style', 'balanced')
        preferences = self.player_stats.get('preferences', {})
        
        strategy = {
            'personality': 'balanced',
            'aggressiveness': 1.0,
            'defensiveness': 1.0,
            'focus_area': 'all'
        }
        
        # Điều chỉnh chiến thuật dựa trên phong cách người chơi
        if player_style == 'edge_focused':
            # Người chơi thích đánh biên -> AI tập trung trung tâm
            strategy['focus_area'] = 'center'
            strategy['aggressiveness'] = 1.2  # Tấn công mạnh vào trung tâm
            strategy['personality'] = 'aggressive'
        
        elif player_style == 'center_focused':
            # Người chơi thích trung tâm -> AI mở rộng ra biên
            strategy['focus_area'] = 'edge'
            strategy['defensiveness'] = 1.3  # Phòng thủ tốt
            strategy['personality'] = 'defensive'
        
        # Điều chỉnh dựa trên preferences
        edge_ratio = preferences.get('edge_ratio', 0.0)
        center_ratio = preferences.get('center_ratio', 0.0)
        
        if edge_ratio > 0.5:
            strategy['personality'] = 'aggressive'
        elif center_ratio > 0.5:
            strategy['personality'] = 'defensive'
        
        return strategy
    
    def should_adjust_strategy(self) -> bool:
        """Kiểm tra xem có nên điều chỉnh chiến thuật không"""
        games_played = self.player_stats.get('games_played', 0)
        return games_played >= 10  # Cần ít nhất 10 game để học
    
    def get_player_summary(self) -> Dict:
        """Lấy tóm tắt thông tin người chơi"""
        return {
            'player_id': self.current_player_id,
            'style': self.player_stats.get('style', 'balanced'),
            'games_played': self.player_stats.get('games_played', 0),
            'last_played': self.player_stats.get('last_played', None),
            'adaptive_strategy': self.get_adaptive_strategy() if self.should_adjust_strategy() else None
        }
    
    def reset_player_stats(self):
        """Reset thống kê người chơi"""
        self.player_stats = {
            'style': 'balanced',
            'preferences': {},
            'games_played': 0,
            'last_played': None
        }
        self.db_manager.save_player_profile(self.current_player_id, 'balanced', {})
