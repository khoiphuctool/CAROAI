from typing import List, Dict, Optional, Tuple, TYPE_CHECKING
from database.db_manager import DatabaseManager
from game_engine.board import Board, Player
from evaluation_engine.evaluator import EvaluationEngine
from datetime import datetime

if TYPE_CHECKING:
    from search_engine.search_engine import SearchEngine

class MistakeLibrary:
    """Mistake Library - Theo dõi và phân tích sai lầm của AI"""
    
    def __init__(self, db_manager: DatabaseManager, search_engine: 'SearchEngine', 
                 evaluator: EvaluationEngine, version: str = "1.0"):
        self.db_manager = db_manager
        self.search_engine = search_engine
        self.evaluator = evaluator
        self.version = version
    
    def record_mistake(self, board: Board, ai_move: Tuple[int, int], 
                      best_move: Tuple[int, int], reason: str, 
                      severity: str = "medium"):
        """Ghi nhận sai lầm vào thư viện"""
        board_state = self._serialize_board(board)
        
        self.db_manager.save_mistake(
            board_state=board_state,
            ai_move=ai_move,
            best_move=best_move,
            reason=reason,
            severity=severity,
            version=self.version
        )
    
    def _serialize_board(self, board: Board) -> str:
        """Serialize bàn cờ thành string"""
        rows = []
        for row in range(board.size):
            row_str = ''.join(str(board.get_cell(row, col).value) for col in range(board.size))
            rows.append(row_str)
        return '\n'.join(rows)
    
    def analyze_move_for_mistake(self, board: Board, row: int, col: int, 
                                 player: Player) -> Optional[Dict]:
        """Phân tích nước đi để phát hiện sai lầm"""
        # Tìm nước đi tốt nhất
        best_move, best_score = self._find_best_move(board, player)
        
        if best_move is None:
            return None
        
        # Đánh giá nước đi đã chọn
        temp_board = board.clone()
        temp_board.make_move(row, col, player)
        selected_score = self.evaluator.evaluate(temp_board, player)
        
        # Tính độ lệch
        score_diff = best_score - selected_score
        
        # Nếu độ lệch lớn, coi là sai lầm
        if score_diff > 100:
            severity = "high"
        elif score_diff > 50:
            severity = "medium"
        else:
            return None  # Không phải sai lầm nghiêm trọng
        
        # Xác định lý do
        reason = self._determine_mistake_reason(board, row, col, best_move, score_diff)
        
        return {
            'ai_move': (row, col),
            'best_move': best_move,
            'score_diff': score_diff,
            'severity': severity,
            'reason': reason
        }
    
    def _find_best_move(self, board: Board, player: Player) -> Tuple[Optional[Tuple[int, int]], float]:
        """Tìm nước đi tốt nhất"""
        # Sử dụng search engine với độ sâu nhỏ để nhanh
        best_move, best_score = self.search_engine.search(board, depth=3, player=player)
        return best_move, best_score
    
    def _determine_mistake_reason(self, board: Board, row: int, col: int, 
                                  best_move: Tuple[int, int], score_diff: float) -> str:
        """Xác định lý do sai lầm"""
        # Kiểm tra xem có bỏ sót nước thắng không
        temp_board = board.clone()
        temp_board.make_move(row, col, Player.O if board.get_cell(row, col) == Player.X else Player.X)
        
        if temp_board.check_win(row, col, Player.O if board.get_cell(row, col) == Player.X else Player.X):
            return "Missed winning move - opponent could win"
        
        # Kiểm tra xem có bỏ sót chặn thắng không
        temp_board2 = board.clone()
        temp_board2.make_move(best_move[0], best_move[1], board.get_cell(row, col))
        
        if temp_board2.check_win(best_move[0], best_move[1], board.get_cell(row, col)):
            return "Missed blocking move - could have created winning threat"
        
        # Kiểm tra double threat
        from evaluation_engine.patterns import PatternMatcher, PatternType
        pattern_matcher = PatternMatcher()
        
        # Patterns với nước đi tốt nhất
        temp_board3 = board.clone()
        temp_board3.make_move(best_move[0], best_move[1], board.get_cell(row, col))
        best_patterns = pattern_matcher.find_patterns(temp_board3, board.get_cell(row, col))
        
        # Patterns với nước đi đã chọn
        temp_board4 = board.clone()
        temp_board4.make_move(row, col, board.get_cell(row, col))
        selected_patterns = pattern_matcher.find_patterns(temp_board4, board.get_cell(row, col))
        
        # Đếm threats
        best_live_fours = sum(1 for p, _ in best_patterns if p == PatternType.LIVE_FOUR)
        selected_live_fours = sum(1 for p, _ in selected_patterns if p == PatternType.LIVE_FOUR)
        
        if best_live_fours > selected_live_fours:
            return f"Missed opportunity to create {best_live_fours - selected_live_fours} live four(s)"
        
        best_live_threes = sum(1 for p, _ in best_patterns if p == PatternType.LIVE_THREE)
        selected_live_threes = sum(1 for p, _ in selected_patterns if p == PatternType.LIVE_THREE)
        
        if best_live_threes > selected_live_threes:
            return f"Missed opportunity to create {best_live_threes - selected_live_threes} live three(s)"
        
        return f"Suboptimal move - better position available with {score_diff:.1f} point difference"
    
    def get_mistakes(self, version: str = None, unfixed_only: bool = True) -> List[Dict]:
        """Lấy danh sách sai lầm"""
        return self.db_manager.get_mistakes(version, unfixed_only)
    
    def verify_mistake_fixed(self, mistake_id: int) -> bool:
        """Kiểm tra xem sai lầm đã được sửa chưa"""
        mistake = None
        for m in self.get_mistakes(unfixed_only=False):
            if m['id'] == mistake_id:
                mistake = m
                break
        
        if not mistake:
            return False
        
        # Re-analyze với AI hiện tại
        board = self._deserialize_board(mistake['board_state'])
        ai_move = eval(mistake['ai_move'])
        best_move = eval(mistake['best_move'])
        
        # Kiểm tra xem AI hiện tại có chọn nước tốt nhất không
        analysis = self.analyze_move_for_mistake(board, ai_move[0], ai_move[1], Player.O)
        
        if analysis is None or analysis['score_diff'] < 20:
            # Sai lầm đã được sửa
            self.db_manager.mark_mistake_fixed(mistake_id)
            return True
        
        return False
    
    def _deserialize_board(self, board_state: str) -> Board:
        """Deserialize string thành bàn cờ"""
        rows = board_state.split('\n')
        size = len(rows)
        board = Board(size)
        
        for row in range(size):
            for col in range(size):
                value = int(rows[row][col])
                if value != 0:
                    board.grid[row][col] = Player(value)
        
        return board
    
    def run_mistake_verification(self) -> Dict:
        """Chạy verification cho tất cả sai lầm chưa sửa"""
        mistakes = self.get_mistakes(unfixed_only=True)
        
        results = {
            'total_mistakes': len(mistakes),
            'fixed': 0,
            'still_broken': 0,
            'details': []
        }
        
        for mistake in mistakes:
            is_fixed = self.verify_mistake_fixed(mistake['id'])
            if is_fixed:
                results['fixed'] += 1
                results['details'].append({
                    'id': mistake['id'],
                    'status': 'fixed'
                })
            else:
                results['still_broken'] += 1
                results['details'].append({
                    'id': mistake['id'],
                    'status': 'still_broken'
                })
        
        return results
    
    def get_mistake_statistics(self) -> Dict:
        """Lấy thống kê sai lầm"""
        all_mistakes = self.get_mistakes(unfixed_only=False)
        unfixed_mistakes = self.get_mistakes(unfixed_only=True)
        
        severity_counts = {'high': 0, 'medium': 0, 'low': 0}
        for mistake in all_mistakes:
            severity = mistake.get('severity', 'medium')
            severity_counts[severity] = severity_counts.get(severity, 0) + 1
        
        return {
            'total_mistakes': len(all_mistakes),
            'unfixed_mistakes': len(unfixed_mistakes),
            'fixed_mistakes': len(all_mistakes) - len(unfixed_mistakes),
            'severity_breakdown': severity_counts,
            'current_version': self.version
        }
