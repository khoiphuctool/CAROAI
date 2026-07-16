import time
from typing import Tuple, Optional, List
from game_engine.board import Board, Player, GameState
from .transposition_table import TranspositionTable, ZobristHash
from .move_generator import CandidateMoveGenerator, MoveOrdering
from evaluation_engine.evaluator import EvaluationEngine
from evaluation_engine.ai_personality import AIPersonality, PersonalityType
from learning_engine.opening_book import OpeningBook
from learning_engine.learning_engine import LearningEngine
from learning_engine.adaptive_ai import AdaptiveAI
from learning_engine.mistake_library import MistakeLibrary

class SearchEngine:
    """Search Engine với Negamax, Alpha-Beta Pruning, Iterative Deepening"""
    
    def __init__(self, board_size: int = 15, db_manager=None):
        self.board_size = board_size
        self.tt = TranspositionTable(size_mb=64)
        self.zobrist = ZobristHash(board_size)
        self.move_generator = None
        self.move_ordering = MoveOrdering()
        self.evaluator = EvaluationEngine(board_size)
        
        # Learning components
        self.opening_book = None
        self.learning_engine = None
        if db_manager:
            self.opening_book = OpeningBook(db_manager, board_size)
            self.learning_engine = LearningEngine(db_manager, board_size)
        
        # AI Personality
        self.ai_personality = AIPersonality(self.evaluator, PersonalityType.BALANCED)
        
        # Adaptive AI
        self.adaptive_ai = None
        if db_manager:
            self.adaptive_ai = AdaptiveAI(db_manager)
            self.adaptive_ai.set_player("default")
        
        # Mistake Library
        self.mistake_library = None
        if db_manager:
            self.mistake_library = MistakeLibrary(db_manager, self, self.evaluator)
        
        # Statistics
        self.nodes_searched = 0
        self.search_time = 0
        self.max_depth = 0
        
        # Cấu hình
        self.use_iterative_deepening = True
        self.use_aspiration_window = True
        self.use_lmr = True
        self.lmr_depth = 3
        self.use_opening_book = True
        self.use_learning = True
        
    def set_board(self, board: Board):
        """Set bàn cờ hiện tại"""
        self.move_generator = CandidateMoveGenerator(board)
    
    def search(self, board: Board, depth: int, player: Player) -> Tuple[Tuple[int, int], float]:
        """Tìm nước đi tốt nhất"""
        start_time = time.time()
        self.nodes_searched = 0
        self.max_depth = depth
        
        self.set_board(board)
        
        # Kiểm tra Opening Book trước
        if self.use_opening_book and self.opening_book:
            move_history = [(r, c, p) for r, c, p in board.move_history]
            opening_move = self.opening_book.get_opening_move(board, [(r, c) for r, c, p in move_history])
            if opening_move:
                self.search_time = time.time() - start_time
                return opening_move, 1000  # High score for opening moves
        
        # Kiểm tra Learning Engine
        if self.use_learning and self.learning_engine and self.learning_engine.should_use_learned_move(board):
            learned_move = self.learning_engine.get_learned_move(board, player)
            if learned_move:
                self.search_time = time.time() - start_time
                return learned_move, 500  # Good score for learned moves
        
        # Sử dụng Search Engine thông thường
        if self.use_iterative_deepening:
            best_move, best_score = self._iterative_deepening(board, depth, player)
        else:
            best_move, best_score = self._search_fixed_depth(board, depth, player)
        
        self.search_time = time.time() - start_time
        return best_move, best_score
    
    def _iterative_deepening(self, board: Board, max_depth: int, player: Player) -> Tuple[Optional[Tuple[int, int]], float]:
        """Iterative Deepening Search"""
        best_move = None
        best_score = 0
        alpha = -float('inf')
        beta = float('inf')
        
        for depth in range(1, max_depth + 1):
            if self.use_aspiration_window and depth > 1:
                # Aspiration Window
                window = 50
                alpha = best_score - window
                beta = best_score + window
                
                move, score = self._negamax(board, depth, alpha, beta, player, True)
                
                if score <= alpha or score >= beta:
                    # Window quá hẹp, search lại với window đầy đủ
                    move, score = self._negamax(board, depth, -float('inf'), float('inf'), player, True)
            else:
                move, score = self._negamax(board, depth, -float('inf'), float('inf'), player, True)
            
            if move is not None:
                best_move = move
                best_score = score
            
            # Nếu tìm thấy nước thắng, dừng ngay
            if abs(score) > 10000:
                break
        
        return best_move, best_score
    
    def _search_fixed_depth(self, board: Board, depth: int, player: Player) -> Tuple[Optional[Tuple[int, int]], float]:
        """Search với độ sâu cố định"""
        return self._negamax(board, depth, -float('inf'), float('inf'), player, True)
    
    def _negamax(self, board: Board, depth: int, alpha: float, beta: float, 
                 player: Player, is_root: bool = False) -> Tuple[Optional[Tuple[int, int]], float]:
        """Negamax với Alpha-Beta Pruning"""
        self.nodes_searched += 1
        
        # Kiểm tra terminal state
        game_state = board.check_game_state()
        if game_state == GameState.X_WINS:
            return (None, -100000 + (self.max_depth - depth))
        elif game_state == GameState.O_WINS:
            return (None, 100000 - (self.max_depth - depth))
        elif game_state == GameState.DRAW:
            return (None, 0)
        
        if depth == 0:
            return (None, self._quiescence_search(board, alpha, beta, player, 4))
        
        # Transposition Table lookup
        board_hash = self.zobrist.compute_hash(board)
        tt_result = self.tt.lookup(board_hash, depth, alpha, beta)
        if tt_result is not None:
            score, best_move = tt_result
            if not is_root:
                return (best_move, score)
        
        # Generate candidate moves
        if is_root:
            moves = self.move_generator.generate_ordered_candidates(player)
        else:
            moves = self.move_generator.generate_candidates()
            moves = self.move_ordering.order_moves(moves, depth)
        
        if not moves:
            return (None, 0)
        
        best_move = None
        best_score = -float('inf')
        
        for i, (row, col) in enumerate(moves):
            # Late Move Reduction
            if self.use_lmr and depth >= self.lmr_depth and i > 3:
                reduced_depth = depth - 1
            else:
                reduced_depth = depth
            
            # Make move
            board.make_move(row, col, player)
            
            # Recursive search
            opponent = Player.O if player == Player.X else Player.X
            _, score = self._negamax(board, reduced_depth - 1, -beta, -alpha, opponent, False)
            score = -score
            
            # Undo move
            board.undo_move()
            
            if score > best_score:
                best_score = score
                best_move = (row, col)
                
                # Update killer move
                self.move_ordering.add_killer_move(depth, (row, col))
            
            alpha = max(alpha, score)
            
            # Alpha-Beta cutoff
            if alpha >= beta:
                break
        
        # Store in transposition table
        flag = 'exact'
        if best_score <= alpha:
            flag = 'upper'
        elif best_score >= beta:
            flag = 'lower'
        
        self.tt.store(board_hash, best_score, depth, flag, best_move)
        
        return (best_move, best_score)
    
    def _quiescence_search(self, board: Board, alpha: float, beta: float, 
                          player: Player, depth: int) -> float:
        """Quiescence Search - search tiếp ở các vị trí không yên"""
        self.nodes_searched += 1
        
        # Stand-pat evaluation
        stand_pat = self._evaluate(board, player)
        
        if stand_pat >= beta:
            return beta
        if stand_pat > alpha:
            alpha = stand_pat
        
        if depth == 0:
            return alpha
        
        # Generate only tactical moves (threats)
        moves = self._generate_tactical_moves(board, player)
        
        for row, col in moves:
            board.make_move(row, col, player)
            
            opponent = Player.O if player == Player.X else Player.X
            score = -self._quiescence_search(board, -beta, -alpha, opponent, depth - 1)
            
            board.undo_move()
            
            if score >= beta:
                return beta
            if score > alpha:
                alpha = score
        
        return alpha
    
    def _generate_tactical_moves(self, board: Board, player: Player) -> List[Tuple[int, int]]:
        """Generate các nước đi tactical (threats)"""
        # Tạm thời return empty, sẽ implement sau
        return []
    
    def _evaluate(self, board: Board, player: Player) -> float:
        """Evaluation function sử dụng Evaluation Engine"""
        return self.evaluator.evaluate(board, player)
    
    def get_statistics(self) -> dict:
        """Lấy thống kê search"""
        return {
            'nodes': self.nodes_searched,
            'time': self.search_time,
            'nps': self.nodes_searched / self.search_time if self.search_time > 0 else 0,
            'depth': self.max_depth,
            'tt_hit_rate': self.tt.get_hit_rate()
        }
    
    def clear(self):
        """Xóa cache và statistics"""
        self.tt.clear()
        self.move_ordering.clear()
        self.nodes_searched = 0
        self.search_time = 0
