from typing import List, Dict, Optional
from database.db_manager import DatabaseManager
from game_engine.board import Board, Player
from evaluation_engine.evaluator import EvaluationEngine
from evaluation_engine.patterns import PatternMatcher, PatternType

class ReplayAnalyzer:
    """Replay Analyzer - Phân tích các trận đấu đã lưu"""
    
    def __init__(self, db_manager: DatabaseManager, board_size: int = 15):
        self.db_manager = db_manager
        self.board_size = board_size
        self.evaluator = EvaluationEngine(board_size)
        self.pattern_matcher = PatternMatcher()
    
    def analyze_replay(self, replay_id: int) -> Dict:
        """Phân tích một replay cụ thể"""
        replay = self.db_manager.get_replay(replay_id)
        if not replay:
            return {'error': 'Replay not found'}
        
        moves = eval(replay['moves'])  # Parse moves JSON
        result = replay['result']
        
        analysis = {
            'replay_id': replay_id,
            'total_moves': len(moves),
            'result': result,
            'duration': replay.get('duration', 0),
            'critical_moments': [],
            'pattern_evolution': [],
            'position_scores': [],
            'mistakes': [],
            'insights': []
        }
        
        # Replay game và phân tích từng nước đi
        board = Board(self.board_size)
        
        for i, (row, col, player) in enumerate(moves):
            board.make_move(row, col, player)
            
            # Đánh giá vị trí sau mỗi nước đi
            position_score = self.evaluator.evaluate(board, player)
            analysis['position_scores'].append({
                'move_number': i + 1,
                'player': 'X' if player == Player.X else 'O',
                'score': position_score
            })
            
            # Phân tích patterns
            patterns = self.pattern_matcher.find_patterns(board, player)
            pattern_info = {
                'move_number': i + 1,
                'player': 'X' if player == Player.X else 'O',
                'patterns': [(p.value, pos) for p, pos in patterns]
            }
            analysis['pattern_evolution'].append(pattern_info)
            
            # Tìm critical moments
            if self._is_critical_moment(board, patterns):
                analysis['critical_moments'].append({
                    'move_number': i + 1,
                    'player': 'X' if player == Player.X else 'O',
                    'move': (row, col),
                    'reason': self._get_critical_reason(patterns)
                })
        
        # Tìm mistakes
        analysis['mistakes'] = self._find_mistakes(moves, result)
        
        # Tạo insights
        analysis['insights'] = self._generate_insights(analysis)
        
        return analysis
    
    def _is_critical_moment(self, board: Board, patterns: List) -> bool:
        """Kiểm tra xem có phải moment quan trọng không"""
        pattern_types = [p for p, _ in patterns]
        
        # Critical nếu có live four hoặc live three
        if PatternType.LIVE_FOUR in pattern_types:
            return True
        if PatternType.LIVE_THREE in pattern_types:
            return True
        
        return False
    
    def _get_critical_reason(self, patterns: List) -> str:
        """Lý do moment quan trọng"""
        pattern_types = [p for p, _ in patterns]
        
        if PatternType.LIVE_FOUR in pattern_types:
            return "Created live four - winning threat"
        if PatternType.LIVE_THREE in pattern_types:
            return "Created live three - strong attacking position"
        
        return "Important positional move"
    
    def _find_mistakes(self, moves: List, result: str) -> List[Dict]:
        """Tìm các sai lầm trong replay"""
        mistakes = []
        board = Board(self.board_size)
        
        for i, (row, col, player) in enumerate(moves):
            # Clone board để kiểm tra nước đi tốt hơn
            temp_board = board.clone()
            
            # Đánh giá nước đi đã chọn
            temp_board.make_move(row, col, player)
            selected_score = self.evaluator.evaluate(temp_board, player)
            
            # Tìm nước đi tốt nhất
            best_move, best_score = self._find_best_move(temp_board, player)
            
            if best_move and best_score - selected_score > 50:
                mistakes.append({
                    'move_number': i + 1,
                    'player': 'X' if player == Player.X else 'O',
                    'chosen_move': (row, col),
                    'best_move': best_move,
                    'score_diff': best_score - selected_score,
                    'severity': 'high' if best_score - selected_score > 100 else 'medium'
                })
            
            board.make_move(row, col, player)
        
        return mistakes
    
    def _find_best_move(self, board: Board, player: Player):
        """Tìm nước đi tốt nhất (simplified)"""
        best_move = None
        best_score = float('-inf')
        
        empty_cells = board.get_empty_cells()
        
        # Chỉ xét một số ô để tối ưu
        if len(empty_cells) > 20:
            # Random sample
            import random
            empty_cells = random.sample(empty_cells, min(20, len(empty_cells)))
        
        for row, col in empty_cells:
            temp_board = board.clone()
            temp_board.make_move(row, col, player)
            score = self.evaluator.evaluate(temp_board, player)
            
            if score > best_score:
                best_score = score
                best_move = (row, col)
        
        return best_move, best_score
    
    def _generate_insights(self, analysis: Dict) -> List[str]:
        """Tạo insights từ phân tích"""
        insights = []
        
        # Phân tích kết quả
        result = analysis['result']
        if result == 'X_WINS':
            insights.append("Player X won the game")
        elif result == 'O_WINS':
            insights.append("Player O (AI) won the game")
        else:
            insights.append("Game ended in a draw")
        
        # Phân tích critical moments
        num_critical = len(analysis['critical_moments'])
        if num_critical > 0:
            insights.append(f"Game had {num_critical} critical moments")
        
        # Phân tích mistakes
        num_mistakes = len(analysis['mistakes'])
        if num_mistakes > 0:
            insights.append(f"Found {num_mistakes} potential mistakes")
        
        # Phân tích position scores
        if analysis['position_scores']:
            scores = [s['score'] for s in analysis['position_scores']]
            max_score = max(scores)
            min_score = min(scores)
            insights.append(f"Position score range: {min_score:.1f} to {max_score:.1f}")
        
        return insights
    
    def analyze_multiple_replays(self, replay_ids: List[int]) -> Dict:
        """Phân tích nhiều replays"""
        all_analyses = []
        
        for replay_id in replay_ids:
            analysis = self.analyze_replay(replay_id)
            all_analyses.append(analysis)
        
        # Tổng hợp
        total_games = len(all_analyses)
        total_moves = sum(a['total_moves'] for a in all_analyses)
        total_critical = sum(len(a['critical_moments']) for a in all_analyses)
        total_mistakes = sum(len(a['mistakes']) for a in all_analyses)
        
        result_counts = {'X_WINS': 0, 'O_WINS': 0, 'DRAW': 0}
        for analysis in all_analyses:
            result_counts[analysis['result']] = result_counts.get(analysis['result'], 0) + 1
        
        return {
            'total_games': total_games,
            'total_moves': total_moves,
            'avg_moves_per_game': total_moves / total_games if total_games > 0 else 0,
            'total_critical_moments': total_critical,
            'avg_critical_per_game': total_critical / total_games if total_games > 0 else 0,
            'total_mistakes': total_mistakes,
            'avg_mistakes_per_game': total_mistakes / total_games if total_games > 0 else 0,
            'result_distribution': result_counts,
            'individual_analyses': all_analyses
        }
    
    def get_replay_summary(self, replay_id: int) -> Dict:
        """Lấy tóm tắt nhanh của replay"""
        replay = self.db_manager.get_replay(replay_id)
        if not replay:
            return {'error': 'Replay not found'}
        
        moves = eval(replay['moves'])
        
        return {
            'replay_id': replay_id,
            'date': replay['date'],
            'result': replay['result'],
            'total_moves': len(moves),
            'duration': replay.get('duration', 0),
            'ai_depth': replay.get('ai_depth', 0)
        }
