from typing import Optional, List, Tuple, Dict
from database.db_manager import DatabaseManager
from search_engine.transposition_table import ZobristHash
from game_engine.board import Board, Player

class LearningEngine:
    """Learning Engine - AI học từ kinh nghiệm qua Experience Database"""
    
    def __init__(self, db_manager: DatabaseManager, board_size: int = 15):
        self.db_manager = db_manager
        self.board_size = board_size
        self.zobrist = ZobristHash(board_size)
        
    def save_experience(self, board: Board, move: Tuple[int, int], depth: int, 
                       evaluation: float, result: str, reason: str = ""):
        """Lưu kinh nghiệm sau mỗi nước đi"""
        board_hash = self.zobrist.compute_hash(board)
        
        self.db_manager.save_experience(
            board_hash=board_hash,
            move=move,
            depth=depth,
            evaluation=evaluation,
            result=result,
            reason=reason
        )
    
    def get_learned_move(self, board: Board, player: Player) -> Optional[Tuple[int, int]]:
        """Lấy nước đi đã học từ experience database"""
        board_hash = self.zobrist.compute_hash(board)
        experience = self.db_manager.get_experience(board_hash)
        
        if experience:
            # Kiểm tra xem nước đi có hợp lệ không
            move = tuple(experience['move'])
            if board.is_valid_move(move[0], move[1]):
                # Chỉ sử dụng nếu win rate cao và visit count đủ
                if experience['win_rate'] > 0.6 and experience['visit_count'] >= 3:
                    return move
        
        return None
    
    def update_after_game(self, board: Board, move_history: List[Tuple[int, int]], 
                        result: str, final_evaluation: float):
        """Cập nhật kinh nghiệm sau khi kết thúc game"""
        # Replay game và lưu kinh nghiệm cho từng nước đi
        temp_board = Board(self.board_size)
        
        for i, (row, col, player) in enumerate(move_history):
            temp_board.make_move(row, col, player)
            
            # Lưu kinh nghiệm cho nước đi này
            board_hash = self.zobrist.compute_hash(temp_board)
            
            # Determine result from perspective of current player
            if result == 'draw':
                move_result = 'draw'
            elif (result == 'X_WINS' and player == Player.X) or (result == 'O_WINS' and player == Player.O):
                move_result = 'win'
            else:
                move_result = 'lose'
            
            # Lưu kinh nghiệm
            self.db_manager.save_experience(
                board_hash=board_hash,
                move=(row, col),
                depth=0,  # Không có depth trong game thực
                evaluation=final_evaluation,
                result=move_result,
                reason=f"Game result: {result}"
            )
    
    def get_learning_statistics(self) -> Dict:
        """Lấy thống kê learning"""
        # Lấy tổng số experience entries
        import sqlite3
        cursor = self.db_manager.connection.cursor()
        cursor.execute("SELECT COUNT(*) as count FROM experience")
        total_experiences = cursor.fetchone()['count']
        
        # Lấy average win rate
        cursor.execute("SELECT AVG(win_rate) as avg_win_rate FROM experience WHERE visit_count >= 5")
        avg_win_rate = cursor.fetchone()['avg_win_rate'] or 0.0
        
        # Lấy top experiences
        cursor.execute("""
            SELECT * FROM experience 
            WHERE visit_count >= 5
            ORDER BY win_rate DESC, visit_count DESC
            LIMIT 10
        """)
        top_experiences = [dict(row) for row in cursor.fetchall()]
        
        return {
            'total_experiences': total_experiences,
            'avg_win_rate': avg_win_rate,
            'top_experiences': top_experiences
        }
    
    def should_use_learned_move(self, board: Board) -> bool:
        """Kiểm tra xem có nên dùng nước đi đã học không"""
        # Chỉ dùng learned move khi:
        # - Đã đủ kinh nghiệm (tùy chỉnh)
        # - Không phải trong giai đoạn khai cuộc
        # - Không phải trong giai đoạn endgame
        
        occupied = board.get_occupied_cells()
        
        # Không dùng trong khai cuộc (dùng opening book)
        if len(occupied) < 5:
            return False
        
        # Không dùng trong endgame (dùng exact search)
        if len(occupied) > board.size * board.size - 20:
            return False
        
        return True
    
    def clear_learning(self):
        """Xóa tất cả kinh nghiệm (cẩn thận khi dùng)"""
        cursor = self.db_manager.connection.cursor()
        cursor.execute("DELETE FROM experience")
        self.db_manager.connection.commit()


class ReplayAnalyzer:
    """Phân tích replay để học từ sai lầm"""
    
    def __init__(self, db_manager: DatabaseManager, board_size: int = 15):
        self.db_manager = db_manager
        self.board_size = board_size
        self.zobrist = ZobristHash(board_size)
    
    def analyze_replay(self, replay_id: int) -> Dict:
        """Phân tích một replay và tìm sai lầm"""
        replay = self.db_manager.get_replay(replay_id)
        if not replay:
            return {'error': 'Replay not found'}
        
        moves = eval(replay['moves'])  # Parse moves JSON
        result = replay['result']
        
        analysis = {
            'total_moves': len(moves),
            'mistakes': [],
            'critical_moments': [],
            'suggested_improvements': []
        }
        
        # Replay game
        temp_board = Board(self.board_size)
        
        for i, (row, col, player) in enumerate(moves):
            temp_board.make_move(row, col, player)
            
            # Kiểm tra xem có phải nước quyết định không
            if i > 0:
                # Kiểm tra xem nước trước có phải là sai lầm không
                prev_row, prev_col, prev_player = moves[i-1]
                
                # Nếu AI thua, phân tích nước đi của AI
                if (result == 'X_WINS' and prev_player == Player.O) or \
                   (result == 'O_WINS' and prev_player == Player.X):
                    
                    # Lưu vào mistake library
                    board_state = self._serialize_board(temp_board)
                    self.db_manager.save_mistake(
                        board_state=board_state,
                        ai_move=(prev_row, prev_col),
                        best_move=(row, col),  # Nước đi của đối thủ
                        reason="Lost game - opponent made winning move",
                        severity="high"
                    )
                    
                    analysis['mistakes'].append({
                        'move_number': i,
                        'move': (prev_row, prev_col),
                        'reason': 'Allowed opponent to create winning position'
                    })
        
        return analysis
    
    def _serialize_board(self, board: Board) -> str:
        """Serialize bàn cờ thành string"""
        rows = []
        for row in range(board.size):
            row_str = ''.join(str(board.get_cell(row, col).value) for col in range(board.size))
            rows.append(row_str)
        return '\n'.join(rows)
    
    def analyze_all_replays(self) -> Dict:
        """Phân tích tất cả replays"""
        replays = self.db_manager.get_all_replays(limit=100)
        
        total_analysis = {
            'total_replays': len(replays),
            'total_mistakes': 0,
            'common_mistakes': {}
        }
        
        for replay in replays:
            analysis = self.analyze_replay(replay['id'])
            total_analysis['total_mistakes'] += len(analysis['mistakes'])
        
        return total_analysis
