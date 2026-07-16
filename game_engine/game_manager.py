from typing import Optional, Callable
from .board import Board, Player, GameState

class GameManager:
    def __init__(self, board_size: int = 15):
        self.board = Board(board_size)
        self.game_state = GameState.PLAYING
        self.on_move_callback: Optional[Callable] = None
        self.on_game_end_callback: Optional[Callable] = None
        
    def reset(self):
        """Reset game về trạng thái ban đầu"""
        self.board.reset()
        self.game_state = GameState.PLAYING
        
    def make_move(self, row: int, col: int) -> bool:
        """Thực hiện nước đi và kiểm tra game state"""
        if self.game_state != GameState.PLAYING:
            return False
            
        if not self.board.make_move(row, col):
            return False
            
        self.game_state = self.board.check_game_state()
        
        if self.on_move_callback:
            self.on_move_callback(row, col, self.board.current_player)
            
        if self.game_state != GameState.PLAYING and self.on_game_end_callback:
            self.on_game_end_callback(self.game_state)
            
        return True
    
    def undo_move(self) -> bool:
        """Hoàn tác nước đi"""
        if not self.board.undo_move():
            return False
        self.game_state = GameState.PLAYING
        return True
    
    def get_valid_moves(self):
        """Lấy danh sách nước đi hợp lệ"""
        return self.board.get_empty_cells()
    
    def is_game_over(self) -> bool:
        """Kiểm tra game đã kết thúc chưa"""
        return self.game_state != GameState.PLAYING
    
    def get_winner(self) -> Optional[Player]:
        """Lấy người chiến thắng"""
        if self.game_state == GameState.X_WINS:
            return Player.X
        elif self.game_state == GameState.O_WINS:
            return Player.O
        return None
