from PySide6.QtGui import QColor, QPalette
from PySide6.QtCore import Qt

class Theme:
    DARK = "dark"
    LIGHT = "light"

def get_palette(theme: str = Theme.DARK):
    """Lấy palette theo theme"""
    palette = QPalette()
    
    if theme == Theme.DARK:
        # Dark theme colors
        palette.setColor(QPalette.Window, QColor(53, 53, 53))
        palette.setColor(QPalette.WindowText, Qt.white)
        palette.setColor(QPalette.Base, QColor(25, 25, 25))
        palette.setColor(QPalette.AlternateBase, QColor(53, 53, 53))
        palette.setColor(QPalette.ToolTipBase, Qt.white)
        palette.setColor(QPalette.ToolTipText, Qt.white)
        palette.setColor(QPalette.Text, Qt.white)
        palette.setColor(QPalette.Button, QColor(53, 53, 53))
        palette.setColor(QPalette.ButtonText, Qt.white)
        palette.setColor(QPalette.BrightText, Qt.red)
        palette.setColor(QPalette.Link, QColor(42, 130, 218))
        palette.setColor(QPalette.Highlight, QColor(42, 130, 218))
        palette.setColor(QPalette.HighlightedText, Qt.black)
    else:
        # Light theme colors
        palette.setColor(QPalette.Window, QColor(240, 240, 240))
        palette.setColor(QPalette.WindowText, Qt.black)
        palette.setColor(QPalette.Base, QColor(255, 255, 255))
        palette.setColor(QPalette.AlternateBase, QColor(245, 245, 245))
        palette.setColor(QPalette.ToolTipBase, Qt.white)
        palette.setColor(QPalette.ToolTipText, Qt.black)
        palette.setColor(QPalette.Text, Qt.black)
        palette.setColor(QPalette.Button, QColor(240, 240, 240))
        palette.setColor(QPalette.ButtonText, Qt.black)
        palette.setColor(QPalette.BrightText, Qt.red)
        palette.setColor(QPalette.Link, QColor(42, 130, 218))
        palette.setColor(QPalette.Highlight, QColor(42, 130, 218))
        palette.setColor(QPalette.HighlightedText, Qt.white)
    
    return palette

BOARD_COLORS = {
    Theme.DARK: {
        'background': QColor(40, 40, 40),
        'line': QColor(100, 100, 100),
        'x': QColor(66, 165, 245),
        'o': QColor(239, 83, 80),
        'highlight': QColor(255, 193, 7, 100),
        'last_move': QColor(76, 175, 80, 150)
    },
    Theme.LIGHT: {
        'background': QColor(220, 220, 220),
        'line': QColor(50, 50, 50),
        'x': QColor(33, 150, 243),
        'o': QColor(244, 67, 54),
        'highlight': QColor(255, 193, 7, 100),
        'last_move': QColor(76, 175, 80, 150)
    }
}
