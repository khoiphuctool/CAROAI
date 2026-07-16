from PySide6.QtWidgets import QWidget, QSizePolicy
from PySide6.QtCore import Qt, QPoint, Signal
from PySide6.QtGui import QPainter, QPen, QColor, QBrush, QFont
from typing import Optional, Tuple, List
from game_engine.board import Player, Board
from .styles import BOARD_COLORS, Theme

class BoardWidget(QWidget):
    cell_clicked = Signal(int, int)
    
    def __init__(self, board: Board, theme: str = Theme.DARK):
        super().__init__()
        self.board = board
        self.theme = theme
        self.cell_size = 40
        self.margin = 30
        self.highlighted_cell: Optional[Tuple[int, int]] = None
        self.last_move: Optional[Tuple[int, int]] = None
        self.show_heat_map = False
        self.heat_map: List[List[float]] = None
        
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
        self.setMinimumSize(400, 400)
        
    def set_theme(self, theme: str):
        """Đổi theme"""
        self.theme = theme
        self.update()
        
    def set_cell_size(self, size: int):
        """Thay đổi kích thước ô"""
        self.cell_size = size
        self.update()
        
    def highlight_cell(self, row: int, col: int):
        """Highlight ô tại vị trí"""
        self.highlighted_cell = (row, col)
        self.update()
        
    def clear_highlight(self):
        """Xóa highlight"""
        self.highlighted_cell = None
        self.update()
        
    def set_last_move(self, row: int, col: int):
        """Đánh dấu nước đi cuối cùng"""
        self.last_move = (row, col)
        self.update()
        
    def clear_last_move(self):
        """Xóa đánh dấu nước đi cuối cùng"""
        self.last_move = None
        self.update()
    
    def set_heat_map(self, heat_map: List[List[float]]):
        """Set heat map data"""
        self.heat_map = heat_map
        self.show_heat_map = True
        self.update()
    
    def clear_heat_map(self):
        """Xóa heat map"""
        self.show_heat_map = False
        self.heat_map = None
        self.update()
    
    def toggle_heat_map(self):
        """Bật/tắt heat map"""
        self.show_heat_map = not self.show_heat_map
        self.update()
        
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        
        colors = BOARD_COLORS[self.theme]
        
        # Vẽ background
        painter.fillRect(self.rect(), colors['background'])
        
        # Tính toán kích thước
        board_pixel_size = min(self.width(), self.height()) - 2 * self.margin
        self.cell_size = board_pixel_size // self.board.size
        
        # Center board
        start_x = (self.width() - board_pixel_size) // 2
        start_y = (self.height() - board_pixel_size) // 2
        
        # Vẽ lưới
        pen = QPen(colors['line'], 1)
        painter.setPen(pen)
        
        for i in range(self.board.size):
            # Vẽ đường ngang
            y = start_y + i * self.cell_size
            painter.drawLine(start_x, y, start_x + board_pixel_size, y)
            
            # Vẽ đường dọc
            x = start_x + i * self.cell_size
            painter.drawLine(x, start_y, x, start_y + board_pixel_size)
        
        # Vẽ highlight
        if self.highlighted_cell:
            row, col = self.highlighted_cell
            x = start_x + col * self.cell_size
            y = start_y + row * self.cell_size
            painter.fillRect(x, y, self.cell_size, self.cell_size, colors['highlight'])
        
        # Vẽ heat map
        if self.show_heat_map and self.heat_map:
            self._draw_heat_map(painter, start_x, start_y, colors)
        
        # Vẽ đánh dấu nước đi cuối cùng
        if self.last_move:
            row, col = self.last_move
            x = start_x + col * self.cell_size + self.cell_size // 2
            y = start_y + row * self.cell_size + self.cell_size // 2
            radius = self.cell_size // 4
            painter.setBrush(QBrush(colors['last_move']))
            painter.setPen(Qt.NoPen)
            painter.drawEllipse(QPoint(x, y), radius, radius)
        
        # Vẽ quân cờ
        for row in range(self.board.size):
            for col in range(self.board.size):
                cell = self.board.get_cell(row, col)
                if cell != Player.EMPTY:
                    x = start_x + col * self.cell_size + self.cell_size // 2
                    y = start_y + row * self.cell_size + self.cell_size // 2
                    radius = self.cell_size // 2 - 4
                    
                    if cell == Player.X:
                        painter.setBrush(QBrush(colors['x']))
                    else:
                        painter.setBrush(QBrush(colors['o']))
                    
                    painter.setPen(Qt.NoPen)
                    painter.drawEllipse(QPoint(x, y), radius, radius)
    
    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            # Tính toán vị trí click
            board_pixel_size = min(self.width(), self.height()) - 2 * self.margin
            start_x = (self.width() - board_pixel_size) // 2
            start_y = (self.height() - board_pixel_size) // 2
            
            x = event.pos().x() - start_x
            y = event.pos().y() - start_y
            
            if 0 <= x < board_pixel_size and 0 <= y < board_pixel_size:
                col = x // self.cell_size
                row = y // self.cell_size
                
                if 0 <= row < self.board.size and 0 <= col < self.board.size:
                    self.cell_clicked.emit(row, col)
    
    def _draw_heat_map(self, painter, start_x: int, start_y: int, colors: dict):
        """Vẽ heat map trên bàn cờ"""
        if not self.heat_map:
            return
        
        # Tìm giá trị min và max để normalize
        min_val = float('inf')
        max_val = float('-inf')
        
        for row in range(self.board.size):
            for col in range(self.board.size):
                val = self.heat_map[row][col]
                if val > max_val:
                    max_val = val
                if val < min_val:
                    min_val = val
        
        if max_val == min_val:
            return
        
        # Vẽ heat map
        for row in range(self.board.size):
            for col in range(self.board.size):
                if not self.board.is_valid_move(row, col):
                    continue
                
                val = self.heat_map[row][col]
                # Normalize giá trị từ 0-1
                normalized = (val - min_val) / (max_val - min_val)
                
                # Chuyển thành màu (đỏ = cao, xanh = thấp)
                if normalized > 0.7:
                    # Đỏ - rất mạnh
                    alpha = int((normalized - 0.7) / 0.3 * 180)
                    color = QColor(255, 0, 0, alpha)
                elif normalized > 0.4:
                    # Cam - khá mạnh
                    alpha = int((normalized - 0.4) / 0.3 * 150)
                    color = QColor(255, 165, 0, alpha)
                else:
                    # Xanh lá - ít giá trị
                    alpha = int(normalized / 0.4 * 100)
                    color = QColor(0, 255, 0, alpha)
                
                x = start_x + col * self.cell_size
                y = start_y + row * self.cell_size
                painter.fillRect(x, y, self.cell_size, self.cell_size, color)
