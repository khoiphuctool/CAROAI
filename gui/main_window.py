from PySide6.QtWidgets import (QMainWindow, QWidget, QVBoxLayout, QHBoxLayout, 
                               QPushButton, QLabel, QComboBox, QSlider, 
                               QGroupBox, QCheckBox, QSpinBox, QDockWidget,
                               QTextEdit, QTabWidget)
from PySide6.QtCore import Qt, QTimer
from PySide6.QtGui import QAction
from typing import Optional
from game_engine.board import Player, GameState
from game_engine.game_manager import GameManager
from search_engine.search_engine import SearchEngine
from evaluation_engine.evaluator import EvaluationEngine
from evaluation_engine.ai_coach import AICoach
from evaluation_engine.ai_personality import PersonalityType
from database.db_manager import DatabaseManager
from .board_widget import BoardWidget
from .styles import Theme, get_palette

class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Caro AI Engine Pro")
        self.setGeometry(100, 100, 1200, 800)
        
        self.game_manager = GameManager()
        self.current_theme = Theme.DARK
        self.ai_enabled = True
        self.ai_depth = 8
        self.ai_thinking = False
        self.game_start_time = None
        self.ai_coach_enabled = False
        self.ai_personality = PersonalityType.BALANCED
        self.adaptive_ai_enabled = False
        
        # Initialize Database
        self.db_manager = DatabaseManager()
        
        # Initialize AI components with database
        self.search_engine = SearchEngine(board_size=15, db_manager=self.db_manager)
        self.evaluator = EvaluationEngine(board_size=15)
        self.ai_coach = AICoach(self.evaluator)
        
        self.init_ui()
        self.apply_theme()
        
        # Connect game manager callbacks
        self.game_manager.on_move_callback = self.on_move_made
        self.game_manager.on_game_end_callback = self.on_game_end
        
    def init_ui(self):
        """Khởi tạo UI"""
        # Central widget
        central_widget = QWidget()
        self.setCentralWidget(central_widget)
        
        # Main layout
        main_layout = QHBoxLayout(central_widget)
        
        # Left panel - Board
        board_container = QWidget()
        board_layout = QVBoxLayout(board_container)
        
        self.board_widget = BoardWidget(self.game_manager.board, self.current_theme)
        self.board_widget.cell_clicked.connect(self.on_cell_clicked)
        board_layout.addWidget(self.board_widget)
        
        main_layout.addWidget(board_container, stretch=2)
        
        # Right panel - Controls
        controls_container = QWidget()
        controls_layout = QVBoxLayout(controls_container)
        
        # Game controls
        game_group = QGroupBox("Game Controls")
        game_layout = QVBoxLayout()
        
        self.new_game_btn = QPushButton("New Game")
        self.new_game_btn.clicked.connect(self.new_game)
        game_layout.addWidget(self.new_game_btn)
        
        self.undo_btn = QPushButton("Undo")
        self.undo_btn.clicked.connect(self.undo_move)
        game_layout.addWidget(self.undo_btn)
        
        self.redo_btn = QPushButton("Redo")
        self.redo_btn.clicked.connect(self.redo_move)
        game_layout.addWidget(self.redo_btn)
        
        game_group.setLayout(game_layout)
        controls_layout.addWidget(game_group)
        
        # AI Settings
        ai_group = QGroupBox("AI Settings")
        ai_layout = QVBoxLayout()
        
        self.ai_checkbox = QCheckBox("Enable AI")
        self.ai_checkbox.setChecked(True)
        self.ai_checkbox.toggled.connect(self.toggle_ai)
        ai_layout.addWidget(self.ai_checkbox)
        
        ai_layout.addWidget(QLabel("AI Depth:"))
        self.depth_slider = QSlider(Qt.Horizontal)
        self.depth_slider.setRange(1, 15)
        self.depth_slider.setValue(8)
        self.depth_slider.valueChanged.connect(self.change_ai_depth)
        ai_layout.addWidget(self.depth_slider)
        
        self.depth_label = QLabel("Depth: 8")
        ai_layout.addWidget(self.depth_label)
        
        ai_layout.addWidget(QLabel("AI Personality:"))
        self.personality_combo = QComboBox()
        self.personality_combo.addItems(["Balanced", "Aggressive", "Defensive", "Trickster", "Human-like", "Champion"])
        self.personality_combo.currentTextChanged.connect(self.change_ai_personality)
        ai_layout.addWidget(self.personality_combo)
        
        ai_group.setLayout(ai_layout)
        controls_layout.addWidget(ai_group)
        
        # Theme
        theme_group = QGroupBox("Theme")
        theme_layout = QVBoxLayout()
        
        self.theme_combo = QComboBox()
        self.theme_combo.addItems(["Dark", "Light"])
        self.theme_combo.currentTextChanged.connect(self.change_theme)
        theme_layout.addWidget(self.theme_combo)
        
        theme_group.setLayout(theme_layout)
        controls_layout.addWidget(theme_group)
        
        # Visualization
        viz_group = QGroupBox("Visualization")
        viz_layout = QVBoxLayout()
        
        self.heat_map_btn = QPushButton("Toggle Heat Map")
        self.heat_map_btn.setCheckable(True)
        self.heat_map_btn.clicked.connect(self.toggle_heat_map)
        viz_layout.addWidget(self.heat_map_btn)
        
        self.ai_coach_btn = QPushButton("Enable AI Coach")
        self.ai_coach_btn.setCheckable(True)
        self.ai_coach_btn.clicked.connect(self.toggle_ai_coach)
        viz_layout.addWidget(self.ai_coach_btn)
        
        self.adaptive_ai_btn = QPushButton("Enable Adaptive AI")
        self.adaptive_ai_btn.setCheckable(True)
        self.adaptive_ai_btn.clicked.connect(self.toggle_adaptive_ai)
        viz_layout.addWidget(self.adaptive_ai_btn)
        
        viz_group.setLayout(viz_layout)
        controls_layout.addWidget(viz_group)
        
        # Status
        status_group = QGroupBox("Status")
        status_layout = QVBoxLayout()
        
        self.status_label = QLabel("Status: Playing")
        status_layout.addWidget(self.status_label)
        
        self.turn_label = QLabel("Turn: X (Player)")
        status_layout.addWidget(self.turn_label)
        
        self.moves_label = QLabel("Moves: 0")
        status_layout.addWidget(self.moves_label)
        
        status_group.setLayout(status_layout)
        controls_layout.addWidget(status_group)
        
        # AI Info (placeholder for now)
        ai_info_group = QGroupBox("AI Info")
        ai_info_layout = QVBoxLayout()
        
        self.ai_thinking_label = QLabel("AI: Ready")
        ai_info_layout.addWidget(self.ai_thinking_label)
        
        self.depth_info_label = QLabel("Search Depth: -")
        ai_info_layout.addWidget(self.depth_info_label)
        
        self.nodes_label = QLabel("Nodes: -")
        ai_info_layout.addWidget(self.nodes_label)
        
        self.time_label = QLabel("Time: -")
        ai_info_layout.addWidget(self.time_label)
        
        ai_info_group.setLayout(ai_info_layout)
        controls_layout.addWidget(ai_info_group)
        
        # Explain AI (placeholder)
        explain_group = QGroupBox("AI Explanation")
        explain_layout = QVBoxLayout()
        
        self.explain_text = QTextEdit()
        self.explain_text.setReadOnly(True)
        self.explain_text.setMaximumHeight(100)
        explain_layout.addWidget(self.explain_text)
        
        explain_group.setLayout(explain_layout)
        controls_layout.addWidget(explain_group)
        
        controls_layout.addStretch()
        main_layout.addWidget(controls_container, stretch=1)
        
        # Menu bar
        self.create_menu_bar()
        
        # Timer for AI move
        self.ai_timer = QTimer()
        self.ai_timer.setSingleShot(True)
        self.ai_timer.timeout.connect(self.make_ai_move)
    
    def create_menu_bar(self):
        """Tạo menu bar"""
        menubar = self.menuBar()
        
        # File menu
        file_menu = menubar.addMenu("File")
        
        new_action = QAction("New Game", self)
        new_action.triggered.connect(self.new_game)
        file_menu.addAction(new_action)
        
        file_menu.addSeparator()
        
        exit_action = QAction("Exit", self)
        exit_action.triggered.connect(self.close)
        file_menu.addAction(exit_action)
        
        # View menu
        view_menu = menubar.addMenu("View")
        
        dark_action = QAction("Dark Theme", self)
        dark_action.triggered.connect(lambda: self.change_theme("Dark"))
        view_menu.addAction(dark_action)
        
        light_action = QAction("Light Theme", self)
        light_action.triggered.connect(lambda: self.change_theme("Light"))
        view_menu.addAction(light_action)
        
        # AI menu
        ai_menu = menubar.addMenu("AI")
        
        self.ai_enable_action = QAction("Enable AI", self)
        self.ai_enable_action.setCheckable(True)
        self.ai_enable_action.setChecked(True)
        self.ai_enable_action.triggered.connect(self.toggle_ai)
        ai_menu.addAction(self.ai_enable_action)
    
    def apply_theme(self):
        """Áp dụng theme"""
        self.setPalette(get_palette(self.current_theme))
        self.board_widget.set_theme(self.current_theme)
        self.update()
    
    def change_theme(self, theme_name: str):
        """Đổi theme"""
        if theme_name == "Dark":
            self.current_theme = Theme.DARK
        else:
            self.current_theme = Theme.LIGHT
        self.apply_theme()
    
    def toggle_heat_map(self):
        """Bật/tắt heat map"""
        if self.heat_map_btn.isChecked():
            # Generate heat map from evaluator
            heat_map = self.evaluator.get_heat_map(self.game_manager.board, Player.O)
            self.board_widget.set_heat_map(heat_map)
        else:
            self.board_widget.clear_heat_map()
    
    def toggle_ai_coach(self):
        """Bật/tắt AI Coach"""
        self.ai_coach_enabled = self.ai_coach_btn.isChecked()
    
    def toggle_adaptive_ai(self):
        """Bật/tắt Adaptive AI"""
        self.adaptive_ai_enabled = self.adaptive_ai_btn.isChecked()
        if self.adaptive_ai_enabled and self.search_engine.adaptive_ai:
            self.search_engine.adaptive_ai.set_player("default")
    
    def toggle_ai(self, enabled: bool):
        """Bật/tắt AI"""
        self.ai_enabled = enabled
        self.ai_checkbox.setChecked(enabled)
        self.ai_enable_action.setChecked(enabled)
    
    def change_ai_personality(self, personality_name: str):
        """Thay đổi personality của AI"""
        personality_map = {
            "Balanced": PersonalityType.BALANCED,
            "Aggressive": PersonalityType.AGGRESSIVE,
            "Defensive": PersonalityType.DEFENSIVE,
            "Trickster": PersonalityType.TRICKSTER,
            "Human-like": PersonalityType.HUMAN_LIKE,
            "Champion": PersonalityType.CHAMPION
        }
        
        self.ai_personality = personality_map.get(personality_name, PersonalityType.BALANCED)
        self.search_engine.ai_personality.set_personality(self.ai_personality)
    
    def change_ai_depth(self, depth: int):
        """Thay đổi độ sâu AI"""
        self.ai_depth = depth
        self.depth_label.setText(f"Depth: {depth}")
    
    def new_game(self):
        """Bắt đầu game mới"""
        self.game_manager.reset()
        self.board_widget.clear_last_move()
        self.board_widget.clear_highlight()
        self.update_status()
        self.explain_text.clear()
        self.game_start_time = None
    
    def undo_move(self):
        """Hoàn tác nước đi"""
        if self.game_manager.undo_move():
            self.board_widget.clear_last_move()
            if self.game_manager.board.move_history:
                last_row, last_col, _ = self.game_manager.board.move_history[-1]
                self.board_widget.set_last_move(last_row, last_col)
            self.update_status()
    
    def redo_move(self):
        """Redo (chưa implement)"""
        pass
    
    def on_cell_clicked(self, row: int, col: int):
        """Xử lý click vào ô"""
        if self.ai_thinking:
            return
        
        if self.game_manager.is_game_over():
            return
        
        # Bắt đầu tính thời gian khi nước đi đầu tiên
        if self.game_start_time is None and len(self.game_manager.board.move_history) == 0:
            import time
            self.game_start_time = time.time()
        
        # Người chơi đánh (X)
        if self.game_manager.board.current_player == Player.X:
            if self.game_manager.make_move(row, col):
                self.board_widget.set_last_move(row, col)
                
                # AI đánh nếu enabled
                if self.ai_enabled and not self.game_manager.is_game_over():
                    self.ai_thinking = True
                    self.ai_thinking_label.setText("AI: Thinking...")
                    self.ai_timer.start(100)  # Delay nhỏ để UI update
    
    def make_ai_move(self):
        """AI thực hiện nước đi"""
        if not self.ai_enabled or self.game_manager.is_game_over():
            self.ai_thinking = False
            self.ai_thinking_label.setText("AI: Ready")
            return
        
        # Sử dụng Search Engine để tìm nước đi tốt nhất
        try:
            best_move, score = self.search_engine.search(
                self.game_manager.board, 
                self.ai_depth, 
                Player.O
            )
            
            if best_move:
                row, col = best_move
                if self.game_manager.make_move(row, col):
                    self.board_widget.set_last_move(row, col)
                    
                    # Cập nhật AI info
                    stats = self.search_engine.get_statistics()
                    self.depth_info_label.setText(f"Search Depth: {self.ai_depth}")
                    self.nodes_label.setText(f"Nodes: {stats['nodes']:,}")
                    self.time_label.setText(f"Time: {stats['time']:.3f}s")
                    
                    # Lấy giải thích từ evaluator
                    explanation = self.evaluator.get_move_explanation(
                        self.game_manager.board, row, col, Player.O
                    )
                    self.explain_text.setText(explanation)
            else:
                # Nếu không tìm được nước đi, đánh random
                import random
                empty_cells = self.game_manager.get_valid_moves()
                if empty_cells:
                    row, col = random.choice(empty_cells)
                    if self.game_manager.make_move(row, col):
                        self.board_widget.set_last_move(row, col)
        
        except Exception as e:
            # Fallback to random if AI fails
            import random
            empty_cells = self.game_manager.get_valid_moves()
            if empty_cells:
                row, col = random.choice(empty_cells)
                if self.game_manager.make_move(row, col):
                    self.board_widget.set_last_move(row, col)
            self.explain_text.setText(f"AI Error: {str(e)}")
        
        self.ai_thinking = False
        self.ai_thinking_label.setText("AI: Ready")
    
    def on_move_made(self, row: int, col: int, current_player: Player):
        """Callback khi nước đi được thực hiện"""
        self.update_status()
        
        # AI Coach chấm nước đi của người chơi
        if self.ai_coach_enabled and current_player == Player.X:
            try:
                grade, score_diff, explanation = self.ai_coach.grade_move(
                    self.game_manager.board, row, col, Player.X
                )
                coach_text = f"AI Coach: Grade {grade}"
                if score_diff > 0:
                    coach_text += f" (Error: {score_diff:.2f})"
                self.explain_text.setText(f"{coach_text}\n{explanation}")
            except Exception as e:
                self.explain_text.setText(f"AI Coach Error: {str(e)}")
    
    def on_game_end(self, game_state: GameState):
        """Callback khi game kết thúc"""
        if game_state == GameState.X_WINS:
            self.status_label.setText("Status: X Wins!")
            result = "X_WINS"
        elif game_state == GameState.O_WINS:
            self.status_label.setText("Status: O Wins!")
            result = "O_WINS"
        else:
            self.status_label.setText("Status: Draw!")
            result = "DRAW"
        
        # Lưu replay vào database
        if self.game_start_time:
            import time
            duration = time.time() - self.game_start_time
        else:
            duration = 0.0
        
        try:
            self.db_manager.save_replay(
                moves=self.game_manager.board.move_history,
                result=result,
                duration=duration,
                ai_depth=self.ai_depth,
                board_size=15
            )
            self.explain_text.append(f"\nReplay saved to database.")
        except Exception as e:
            self.explain_text.append(f"\nError saving replay: {str(e)}")
        
        # Cập nhật Adaptive AI nếu enabled
        if self.adaptive_ai_enabled and self.search_engine.adaptive_ai:
            try:
                self.search_engine.adaptive_ai.update_player_stats(
                    self.game_manager.board,
                    self.game_manager.board.move_history,
                    result
                )
                self.explain_text.append(f"\nAdaptive AI updated player stats.")
            except Exception as e:
                self.explain_text.append(f"\nError updating adaptive AI: {str(e)}")
    
    def update_status(self):
        """Cập nhật status"""
        if self.game_manager.is_game_over():
            return
        
        self.status_label.setText("Status: Playing")
        
        current = self.game_manager.board.current_player
        if current == Player.X:
            self.turn_label.setText("Turn: X (Player)")
        else:
            self.turn_label.setText("Turn: O (AI)")
        
        moves = len(self.game_manager.board.move_history)
        self.moves_label.setText(f"Moves: {moves}")
    
    def closeEvent(self, event):
        """Đóng application và cleanup"""
        self.db_manager.close()
        event.accept()
