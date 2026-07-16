import sqlite3
from typing import Optional, List, Dict, Any
from datetime import datetime
import json
import os

class DatabaseManager:
    """Quản lý database SQLite cho replay, learning, opening"""
    
    def __init__(self, db_path: str = "caro_ai.db"):
        self.db_path = db_path
        self.connection = None
        self.connect()
        self.create_tables()
    
    def connect(self):
        """Kết nối đến database"""
        self.connection = sqlite3.connect(self.db_path)
        self.connection.row_factory = sqlite3.Row
    
    def close(self):
        """Đóng kết nối"""
        if self.connection:
            self.connection.close()
    
    def create_tables(self):
        """Tạo các bảng cần thiết"""
        cursor = self.connection.cursor()
        
        # Bảng replay - lưu các trận đấu
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS replays (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                date TEXT NOT NULL,
                result TEXT NOT NULL,
                moves TEXT NOT NULL,
                duration REAL,
                ai_depth INTEGER,
                board_size INTEGER
            )
        """)
        
        # Bảng experience - lưu kinh nghiệm AI
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS experience (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                board_hash TEXT NOT NULL UNIQUE,
                move TEXT NOT NULL,
                depth INTEGER,
                evaluation REAL,
                result TEXT,
                win_rate REAL,
                lose_rate REAL,
                visit_count INTEGER DEFAULT 1,
                reason TEXT,
                last_updated TEXT
            )
        """)
        
        # Bảng opening - lưu khai cuộc
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS openings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                sequence TEXT NOT NULL UNIQUE,
                move_count INTEGER,
                win_rate REAL,
                usage_count INTEGER DEFAULT 1,
                last_used TEXT
            )
        """)
        
        # Bảng statistics - lưu thống kê
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS statistics (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                key TEXT NOT NULL UNIQUE,
                value TEXT NOT NULL,
                updated TEXT
            )
        """)
        
        # Bảng mistake_library - thư viện sai lầm
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS mistake_library (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                board_state TEXT NOT NULL,
                ai_move TEXT NOT NULL,
                best_move TEXT NOT NULL,
                reason TEXT NOT NULL,
                severity TEXT,
                version TEXT,
                fixed INTEGER DEFAULT 0,
                date_added TEXT
            )
        """)
        
        # Bảng player_profiles - lưu phong cách người chơi
        cursor.execute("""
            CREATE TABLE IF NOT EXISTS player_profiles (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_id TEXT NOT NULL UNIQUE,
                style TEXT,
                preferences TEXT,
                games_played INTEGER DEFAULT 0,
                last_played TEXT
            )
        """)
        
        self.connection.commit()
    
    # Replay methods
    def save_replay(self, moves: List[tuple], result: str, duration: float, 
                   ai_depth: int, board_size: int = 15) -> int:
        """Lưu replay"""
        cursor = self.connection.cursor()
        moves_json = json.dumps(moves)
        date = datetime.now().isoformat()
        
        cursor.execute("""
            INSERT INTO replays (date, result, moves, duration, ai_depth, board_size)
            VALUES (?, ?, ?, ?, ?, ?)
        """, (date, result, moves_json, duration, ai_depth, board_size))
        
        self.connection.commit()
        return cursor.lastrowid
    
    def get_replay(self, replay_id: int) -> Optional[Dict[str, Any]]:
        """Lấy replay theo ID"""
        cursor = self.connection.cursor()
        cursor.execute("SELECT * FROM replays WHERE id = ?", (replay_id,))
        row = cursor.fetchone()
        
        if row:
            return dict(row)
        return None
    
    def get_all_replays(self, limit: int = 100) -> List[Dict[str, Any]]:
        """Lấy tất cả replays"""
        cursor = self.connection.cursor()
        cursor.execute("SELECT * FROM replays ORDER BY date DESC LIMIT ?", (limit,))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    
    # Experience methods
    def save_experience(self, board_hash: str, move: tuple, depth: int, 
                      evaluation: float, result: str, reason: str = "") -> int:
        """Lưu kinh nghiệm"""
        cursor = self.connection.cursor()
        move_str = json.dumps(move)
        date = datetime.now().isoformat()
        
        # Kiểm tra xem đã tồn tại chưa
        cursor.execute("""
            SELECT visit_count, win_rate, lose_rate FROM experience 
            WHERE board_hash = ?
        """, (board_hash,))
        row = cursor.fetchone()
        
        if row:
            # Cập nhật existing
            visit_count = row['visit_count'] + 1
            win_rate = row['win_rate']
            lose_rate = row['lose_rate']
            
            if result == 'win':
                win_rate = (win_rate * (visit_count - 1) + 1) / visit_count
            elif result == 'lose':
                lose_rate = (lose_rate * (visit_count - 1) + 1) / visit_count
            
            cursor.execute("""
                UPDATE experience 
                SET move = ?, depth = ?, evaluation = ?, result = ?,
                    win_rate = ?, lose_rate = ?, visit_count = ?,
                    reason = ?, last_updated = ?
                WHERE board_hash = ?
            """, (move_str, depth, evaluation, result, win_rate, lose_rate, 
                  visit_count, reason, date, board_hash))
        else:
            # Tạo mới
            win_rate = 1.0 if result == 'win' else 0.0
            lose_rate = 1.0 if result == 'lose' else 0.0
            
            cursor.execute("""
                INSERT INTO experience (board_hash, move, depth, evaluation, result,
                                       win_rate, lose_rate, visit_count, reason, last_updated)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """, (board_hash, move_str, depth, evaluation, result, win_rate, 
                  lose_rate, 1, reason, date))
        
        self.connection.commit()
        return cursor.lastrowid
    
    def get_experience(self, board_hash: str) -> Optional[Dict[str, Any]]:
        """Lấy kinh nghiệm theo board hash"""
        cursor = self.connection.cursor()
        cursor.execute("SELECT * FROM experience WHERE board_hash = ?", (board_hash,))
        row = cursor.fetchone()
        
        if row:
            return dict(row)
        return None
    
    # Opening methods
    def save_opening(self, sequence: List[tuple], move_count: int, 
                    result: str = None) -> int:
        """Lưu khai cuộc"""
        cursor = self.connection.cursor()
        sequence_str = json.dumps(sequence)
        date = datetime.now().isoformat()
        
        cursor.execute("""
            SELECT usage_count, win_rate FROM openings WHERE sequence = ?
        """, (sequence_str,))
        row = cursor.fetchone()
        
        if row:
            # Cập nhật existing
            usage_count = row['usage_count'] + 1
            win_rate = row['win_rate']
            
            if result:
                if result == 'win':
                    win_rate = (win_rate * (usage_count - 1) + 1) / usage_count
                elif result == 'lose':
                    win_rate = (win_rate * (usage_count - 1)) / usage_count
            
            cursor.execute("""
                UPDATE openings 
                SET move_count = ?, win_rate = ?, usage_count = ?, last_used = ?
                WHERE sequence = ?
            """, (move_count, win_rate, usage_count, date, sequence_str))
        else:
            # Tạo mới
            win_rate = 1.0 if result == 'win' else 0.0
            
            cursor.execute("""
                INSERT INTO openings (sequence, move_count, win_rate, usage_count, last_used)
                VALUES (?, ?, ?, ?, ?)
            """, (sequence_str, move_count, win_rate, 1, date))
        
        self.connection.commit()
        return cursor.lastrowid
    
    def get_opening(self, sequence: List[tuple]) -> Optional[Dict[str, Any]]:
        """Lấy khai cuộc theo sequence"""
        cursor = self.connection.cursor()
        sequence_str = json.dumps(sequence)
        cursor.execute("SELECT * FROM openings WHERE sequence = ?", (sequence_str,))
        row = cursor.fetchone()
        
        if row:
            return dict(row)
        return None
    
    def get_best_openings(self, limit: int = 10) -> List[Dict[str, Any]]:
        """Lấy các khai cuộc tốt nhất"""
        cursor = self.connection.cursor()
        cursor.execute("""
            SELECT * FROM openings 
            WHERE usage_count >= 5
            ORDER BY win_rate DESC, usage_count DESC 
            LIMIT ?
        """, (limit,))
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    
    # Statistics methods
    def save_statistic(self, key: str, value: Any):
        """Lưu thống kê"""
        cursor = self.connection.cursor()
        value_str = json.dumps(value)
        date = datetime.now().isoformat()
        
        cursor.execute("""
            INSERT OR REPLACE INTO statistics (key, value, updated)
            VALUES (?, ?, ?)
        """, (key, value_str, date))
        
        self.connection.commit()
    
    def get_statistic(self, key: str) -> Optional[Any]:
        """Lấy thống kê"""
        cursor = self.connection.cursor()
        cursor.execute("SELECT value FROM statistics WHERE key = ?", (key,))
        row = cursor.fetchone()
        
        if row:
            return json.loads(row['value'])
        return None
    
    # Mistake Library methods
    def save_mistake(self, board_state: str, ai_move: tuple, best_move: tuple, 
                    reason: str, severity: str = "medium", version: str = "1.0") -> int:
        """Lưu sai lầm vào thư viện"""
        cursor = self.connection.cursor()
        ai_move_str = json.dumps(ai_move)
        best_move_str = json.dumps(best_move)
        date = datetime.now().isoformat()
        
        cursor.execute("""
            INSERT INTO mistake_library (board_state, ai_move, best_move, reason, 
                                          severity, version, date_added)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        """, (board_state, ai_move_str, best_move_str, reason, severity, version, date))
        
        self.connection.commit()
        return cursor.lastrowid
    
    def get_mistakes(self, version: str = None, fixed_only: bool = False) -> List[Dict[str, Any]]:
        """Lấy danh sách sai lầm"""
        cursor = self.connection.cursor()
        
        if version:
            cursor.execute("""
                SELECT * FROM mistake_library 
                WHERE version = ? AND fixed = ?
                ORDER BY date_added DESC
            """, (version, 1 if fixed_only else 0))
        else:
            cursor.execute("""
                SELECT * FROM mistake_library 
                WHERE fixed = ?
                ORDER BY date_added DESC
            """, (1 if fixed_only else 0,))
        
        rows = cursor.fetchall()
        return [dict(row) for row in rows]
    
    def mark_mistake_fixed(self, mistake_id: int):
        """Đánh dấu sai lầm đã sửa"""
        cursor = self.connection.cursor()
        cursor.execute("""
            UPDATE mistake_library SET fixed = 1 WHERE id = ?
        """, (mistake_id,))
        self.connection.commit()
    
    # Player Profile methods
    def save_player_profile(self, player_id: str, style: str = "balanced", 
                           preferences: Dict = None) -> int:
        """Lưu profile người chơi"""
        cursor = self.connection.cursor()
        preferences_str = json.dumps(preferences or {})
        date = datetime.now().isoformat()
        
        cursor.execute("""
            INSERT OR REPLACE INTO player_profiles (player_id, style, preferences, last_played)
            VALUES (?, ?, ?, ?)
        """, (player_id, style, preferences_str, date))
        
        self.connection.commit()
        return cursor.lastrowid
    
    def get_player_profile(self, player_id: str) -> Optional[Dict[str, Any]]:
        """Lấy profile người chơi"""
        cursor = self.connection.cursor()
        cursor.execute("SELECT * FROM player_profiles WHERE player_id = ?", (player_id,))
        row = cursor.fetchone()
        
        if row:
            profile = dict(row)
            profile['preferences'] = json.loads(profile['preferences'])
            return profile
        return None
    
    def update_player_games(self, player_id: str):
        """Cập nhật số game đã chơi"""
        cursor = self.connection.cursor()
        date = datetime.now().isoformat()
        
        cursor.execute("""
            UPDATE player_profiles 
            SET games_played = games_played + 1, last_played = ?
            WHERE player_id = ?
        """, (date, player_id))
        
        self.connection.commit()
    
    # Export/Import
    def export_database(self, export_path: str):
        """Xuất database"""
        import shutil
        shutil.copy2(self.db_path, export_path)
    
    def import_database(self, import_path: str):
        """Nhập database"""
        import shutil
        self.close()
        shutil.copy2(import_path, self.db_path)
        self.connect()
