"""
War Tracker - Tracciamento partecipazione guerre
"""

import logging
from datetime import datetime
from typing import Dict, List

logger = logging.getLogger(__name__)


class WarTracker:
    """Gestisce il tracciamento delle partecipazioni alle guerre"""
    
    def __init__(self, db_manager):
        self.db = db_manager
    
    def record_war_participation(self, player_tag: str, player_name: str, 
                                  attacks_made: int, war_start_time: str = None):
        """Registra la partecipazione di un giocatore a una guerra"""
        
        # Determina se ha completato (2 attacchi standard)
        completed = attacks_made >= 2
        
        # Genera war_id basato sul timestamp
        if war_start_time:
            war_id = war_start_time
        else:
            war_id = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        
        conn = self.db._get_connection() if hasattr(self.db, '_get_connection') else None
        
        # Usa il metodo del database manager
        import sqlite3
        conn = sqlite3.connect(self.db.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO war_participation 
                (war_id, player_tag, player_name, attacks_made, attacks_expected, completed)
                VALUES (?, ?, ?, ?, ?, ?)
            ''', (war_id, player_tag, player_name, attacks_made, 2, 1 if completed else 0))
            
            conn.commit()
            logger.info(f"Registrata partecipazione guerra: {player_name} - {attacks_made} attacchi")
            return True
            
        except Exception as e:
            logger.error(f"Errore registrazione partecipazione: {e}")
            return False
        finally:
            conn.close()
    
    def get_war_history(self, player_tag: str, limit: int = 10) -> List[Dict]:
        """Recupera lo storico guerre di un giocatore"""
        import sqlite3
        conn = sqlite3.connect(self.db.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT war_id, player_name, attacks_made, attacks_expected, 
                       completed, ships_attacked, timestamp
                FROM war_participation
                WHERE player_tag = ?
                ORDER BY timestamp DESC
                LIMIT ?
            ''', (player_tag, limit))
            
            history = []
            for row in cursor.fetchall():
                history.append({
                    'war_id': row[0],
                    'player_name': row[1],
                    'attacks_made': row[2],
                    'attacks_expected': row[3],
                    'completed': bool(row[4]),
                    'ships_attacked': bool(row[5]),
                    'timestamp': row[6]
                })
            
            return history
            
        except Exception as e:
            logger.error(f"Errore recupero storico guerre: {e}")
            return []
        finally:
            conn.close()
    
    def get_consecutive_stats(self, player_tag: str) -> Dict:
        """Calcola le statistiche consecutive per un giocatore"""
        history = self.get_war_history(player_tag, limit=20)
        
        if not history:
            return {
                'consecutive_completed': 0,
                'consecutive_incomplete': 0,
                'total_wars': 0,
                'completion_rate': 0
            }
        
        # Calcola serie consecutive partendo dall'ultima guerra
        consecutive_completed = 0
        consecutive_incomplete = 0
        counting_completed = None  # None = non determinato, True = sto contando completi, False = sto contando incompleti
        
        for war in history:
            is_completed = war['completed']
            
            if counting_completed is None:
                counting_completed = is_completed
            
            if is_completed == counting_completed:
                if is_completed:
                    consecutive_completed += 1
                else:
                    consecutive_incomplete += 1
            else:
                break
        
        total_wars = len(history)
        completed_wars = sum(1 for w in history if w['completed'])
        completion_rate = (completed_wars / total_wars * 100) if total_wars > 0 else 0
        
        return {
            'consecutive_completed': consecutive_completed,
            'consecutive_incomplete': consecutive_incomplete,
            'total_wars': total_wars,
            'completion_rate': completion_rate
        }
    
    def mark_ship_attack(self, player_tag: str, war_id: str):
        """Segna che un giocatore ha attaccato la nave (violazione)"""
        import sqlite3
        conn = sqlite3.connect(self.db.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                UPDATE war_participation 
                SET ships_attacked = 1
                WHERE player_tag = ? AND war_id = ?
            ''', (player_tag, war_id))
            
            conn.commit()
            logger.warning(f"Segnalato attacco nave: {player_tag} nella guerra {war_id}")
            return True
            
        except Exception as e:
            logger.error(f"Errore marcatura attacco nave: {e}")
            return False
        finally:
            conn.close()
