from typing import List, Dict, Optional, Callable
from game_engine.board import Board, Player, GameState
from game_engine.game_manager import GameManager
from search_engine.search_engine import SearchEngine
from database.db_manager import DatabaseManager
from learning_engine.replay_analyzer import ReplayAnalyzer
import time
import random

class SelfPlay:
    """Self Play - AI tự chơi với AI để học và cải thiện"""
    
    def __init__(self, db_manager: DatabaseManager, search_engine: SearchEngine, 
                 board_size: int = 15):
        self.db_manager = db_manager
        self.search_engine = search_engine
        self.board_size = board_size
        self.replay_analyzer = ReplayAnalyzer(db_manager, board_size)
        
    def play_game(self, depth_x: int = 6, depth_o: int = 6, 
                  personality_x = None, personality_o = None) -> Dict:
        """Chơi một trận self-play giữa 2 AI"""
        board = Board(self.board_size)
        game_manager = GameManager()
        game_manager.board = board
        
        move_history = []
        start_time = time.time()
        
        # Set personalities if provided
        if personality_x:
            self.search_engine.ai_personality.set_personality(personality_x)
        if personality_o:
            self.search_engine.ai_personality.set_personality(personality_o)
        
        while not game_manager.is_game_over():
            current_player = game_manager.board.current_player
            depth = depth_x if current_player == Player.X else depth_o
            
            # AI move
            best_move, _ = self.search_engine.search(board, depth, current_player)
            
            if best_move:
                row, col = best_move
                game_manager.make_move(row, col)
                move_history.append((row, col, current_player))
            else:
                # No valid moves - draw
                break
        
        duration = time.time() - start_time
        result = game_manager.check_game_state()
        
        # Convert result to string
        if result == GameState.X_WINS:
            result_str = "X_WINS"
        elif result == GameState.O_WINS:
            result_str = "O_WINS"
        else:
            result_str = "DRAW"
        
        # Save replay
        replay_id = self.db_manager.save_replay(
            moves=move_history,
            result=result_str,
            duration=duration,
            ai_depth=max(depth_x, depth_o),
            board_size=self.board_size
        )
        
        # Analyze replay
        analysis = self.replay_analyzer.analyze_replay(replay_id)
        
        return {
            'replay_id': replay_id,
            'result': result_str,
            'moves': len(move_history),
            'duration': duration,
            'analysis': analysis
        }
    
    def play_tournament(self, num_games: int = 100, depth_x: int = 6, 
                       depth_o: int = 6) -> Dict:
        """Chạy tournament với nhiều trận"""
        results = {
            'x_wins': 0,
            'o_wins': 0,
            'draws': 0,
            'total_games': num_games,
            'replay_ids': [],
            'statistics': {}
        }
        
        for i in range(num_games):
            print(f"Playing game {i+1}/{num_games}...")
            game_result = self.play_game(depth_x, depth_o)
            
            if game_result['result'] == 'X_WINS':
                results['x_wins'] += 1
            elif game_result['result'] == 'O_WINS':
                results['o_wins'] += 1
            else:
                results['draws'] += 1
            
            results['replay_ids'].append(game_result['replay_id'])
        
        # Calculate statistics
        results['statistics'] = {
            'x_win_rate': results['x_wins'] / num_games * 100,
            'o_win_rate': results['o_wins'] / num_games * 100,
            'draw_rate': results['draws'] / num_games * 100,
            'avg_moves': sum(game['moves'] for game in [self.play_game(depth_x, depth_o) for _ in range(10)]) / 10  # Sample
        }
        
        return results
    
    def play_evolution(self, generations: int = 10, games_per_gen: int = 50) -> Dict:
        """Chạy evolution - AI cải thiện qua các thế hệ"""
        evolution_results = {
            'generations': [],
            'final_stats': {}
        }
        
        current_depth = 4
        
        for gen in range(generations):
            print(f"Generation {gen+1}/{generations} with depth {current_depth}")
            
            # Play tournament
            tournament_results = self.play_tournament(games_per_gen, current_depth, current_depth)
            
            gen_stats = {
                'generation': gen + 1,
                'depth': current_depth,
                'x_win_rate': tournament_results['statistics']['x_win_rate'],
                'o_win_rate': tournament_results['statistics']['o_win_rate'],
                'draw_rate': tournament_results['statistics']['draw_rate']
            }
            
            evolution_results['generations'].append(gen_stats)
            
            # Increase depth for next generation
            if gen < generations - 1:
                current_depth += 1
        
        evolution_results['final_stats'] = {
            'total_generations': generations,
            'final_depth': current_depth,
            'improvement': self._calculate_improvement(evolution_results['generations'])
        }
        
        return evolution_results
    
    def _calculate_improvement(self, generation_stats: List[Dict]) -> Dict:
        """Tính toán sự cải thiện qua các thế hệ"""
        if len(generation_stats) < 2:
            return {'improvement': 0.0}
        
        first_gen = generation_stats[0]
        last_gen = generation_stats[-1]
        
        # Improvement = reduction in draw rate (more decisive games)
        draw_improvement = first_gen['draw_rate'] - last_gen['draw_rate']
        
        return {
            'draw_rate_improvement': draw_improvement,
            'depth_increase': last_gen['depth'] - first_gen['depth']
        }
    
    def play_with_randomness(self, num_games: int = 50, randomness: float = 0.1) -> Dict:
        """Chơi với độ ngẫu nhiên để khám phá các thế cờ mới"""
        results = {
            'total_games': num_games,
            'x_wins': 0,
            'o_wins': 0,
            'draws': 0,
            'replay_ids': []
        }
        
        for i in range(num_games):
            board = Board(self.board_size)
            game_manager = GameManager()
            game_manager.board = board
            
            move_history = []
            
            while not game_manager.is_game_over():
                current_player = game_manager.board.current_player
                
                # Thêm randomness
                if random.random() < randomness:
                    # Random move
                    empty_cells = board.get_empty_cells()
                    if empty_cells:
                        row, col = random.choice(empty_cells)
                    else:
                        break
                else:
                    # AI move
                    best_move, _ = self.search_engine.search(board, 6, current_player)
                    if best_move:
                        row, col = best_move
                    else:
                        break
                
                game_manager.make_move(row, col)
                move_history.append((row, col, current_player))
            
            result = game_manager.check_game_state()
            
            if result == GameState.X_WINS:
                results['x_wins'] += 1
                result_str = "X_WINS"
            elif result == GameState.O_WINS:
                results['o_wins'] += 1
                result_str = "O_WINS"
            else:
                results['draws'] += 1
                result_str = "DRAW"
            
            # Save replay
            replay_id = self.db_manager.save_replay(
                moves=move_history,
                result=result_str,
                duration=0.0,
                ai_depth=6,
                board_size=self.board_size
            )
            results['replay_ids'].append(replay_id)
        
        return results
