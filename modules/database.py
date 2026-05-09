"""
Database Manager per Clash Royale Clan War Manager
Gestione database SQLite per membri, guerre, e statistiche
"""

import sqlite3
from datetime import datetime
from typing import Optional, List, Dict
import logging

logger = logging.getLogger(__name__)


class DatabaseManager:
    """Gestione database SQLite"""
    
    def __init__(self, db_path: str):
        self.db_path = db_path
        self.init_database()
    
    def init_database(self):
        """Inizializza il database con tutte le tabelle necessarie"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        # Tabella membri del clan
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS members (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_tag TEXT UNIQUE NOT NULL,
                player_name TEXT NOT NULL,
                telegram_username TEXT,
                role TEXT DEFAULT 'Member',
                joined_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_active TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabella guerre
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS wars (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                war_id TEXT UNIQUE,
                start_time TIMESTAMP,
                end_time TIMESTAMP,
                opponent_name TEXT,
                result TEXT,
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        ''')
        
        # Tabella partecipazione guerre
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS war_participation (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                war_id TEXT NOT NULL,
                player_tag TEXT NOT NULL,
                player_name TEXT,
                attacks_made INTEGER DEFAULT 0,
                attacks_expected INTEGER DEFAULT 2,
                completed BOOLEAN DEFAULT 0,
                ships_attacked BOOLEAN DEFAULT 0,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (war_id) REFERENCES wars(war_id),
                FOREIGN KEY (player_tag) REFERENCES members(player_tag)
            )
        ''')
        
        # Tabella promozioni/retrocessioni
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS role_changes (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_tag TEXT NOT NULL,
                old_role TEXT,
                new_role TEXT,
                reason TEXT,
                automatic BOOLEAN DEFAULT 0,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (player_tag) REFERENCES members(player_tag)
            )
        ''')
        
        # Tabella richiami/ammonizioni
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS warnings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_tag TEXT NOT NULL,
                reason TEXT NOT NULL,
                issued_by TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                resolved BOOLEAN DEFAULT 0,
                FOREIGN KEY (player_tag) REFERENCES members(player_tag)
            )
        ''')
        
        # Tabella comportamenti sospetti
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS suspicious_activities (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                player_tag TEXT NOT NULL,
                activity_type TEXT,
                description TEXT,
                severity TEXT,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                reviewed BOOLEAN DEFAULT 0,
                FOREIGN KEY (player_tag) REFERENCES members(player_tag)
            )
        ''')
        
        # Indici per performance
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_war_participation_player ON war_participation(player_tag)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_war_participation_war ON war_participation(war_id)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_warnings_player ON warnings(player_tag)')
        
        conn.commit()
        conn.close()
        
        logger.info("Database inizializzato con successo")
    
    def add_member(self, player_tag: str, player_name: str, telegram_username: Optional[str] = None, role: str = 'Member'):
        """Aggiunge o aggiorna un membro del clan"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT OR REPLACE INTO members (player_tag, player_name, telegram_username, role, last_active)
                VALUES (?, ?, ?, ?, ?)
            ''', (player_tag, player_name, telegram_username, role, datetime.now()))
            
            conn.commit()
            logger.info(f"Membro aggiunto/aggiornato: {player_name} ({player_tag})")
            return True
            
        except Exception as e:
            logger.error(f"Errore nell'aggiunta membro: {e}")
            return False
        finally:
            conn.close()
    
    def update_telegram_username(self, player_tag: str, telegram_username: str):
        """Aggiorna l'username Telegram di un giocatore"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                UPDATE members 
                SET telegram_username = ?, last_active = ?
                WHERE player_tag = ?
            ''', (telegram_username, datetime.now(), player_tag))
            
            conn.commit()
            return cursor.rowcount > 0
            
        except Exception as e:
            logger.error(f"Errore aggiornamento username Telegram: {e}")
            return False
        finally:
            conn.close()
    
    def get_telegram_username(self, player_tag: str) -> Optional[str]:
        """Recupera l'username Telegram di un giocatore"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('SELECT telegram_username FROM members WHERE player_tag = ?', (player_tag,))
            result = cursor.fetchone()
            return result[0] if result else None
            
        except Exception as e:
            logger.error(f"Errore recupero username Telegram: {e}")
            return None
        finally:
            conn.close()
    
    def get_all_players(self) -> List[Dict]:
        """Recupera tutti i giocatori dal database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT player_tag, player_name, telegram_username, role, joined_date, last_active
                FROM members
                ORDER BY player_name
            ''')
            
            players = []
            for row in cursor.fetchall():
                players.append({
                    'player_tag': row[0],
                    'player_name': row[1],
                    'telegram_username': row[2],
                    'role': row[3],
                    'joined_date': row[4],
                    'last_active': row[5]
                })
            
            return players
            
        except Exception as e:
            logger.error(f"Errore recupero giocatori: {e}")
            return []
        finally:
            conn.close()
    
    def get_player_war_stats(self, player_tag: str) -> Dict:
        """Recupera le statistiche guerra di un giocatore"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Totale guerre giocate
            cursor.execute('''
                SELECT COUNT(*) as total, 
                       SUM(CASE WHEN completed = 1 THEN 1 ELSE 0 END) as completed,
                       SUM(attacks_made) as total_attacks
                FROM war_participation
                WHERE player_tag = ?
            ''', (player_tag,))
            
            result = cursor.fetchone()
            stats = {
                'wars_played': result[0] or 0,
                'wars_completed': result[1] or 0,
                'total_attacks': result[2] or 0
            }
            
            # Calcola serie consecutive di guerre completate
            cursor.execute('''
                SELECT completed, timestamp
                FROM war_participation
                WHERE player_tag = ?
                ORDER BY timestamp DESC
                LIMIT 10
            ''', (player_tag,))
            
            consecutive_completed = 0
            consecutive_incomplete = 0
            
            for row in cursor.fetchall():
                if row[0] == 1:  # completed
                    if consecutive_incomplete == 0:
                        consecutive_completed += 1
                else:
                    if consecutive_completed == 0:
                        consecutive_incomplete += 1
                    break
            
            stats['consecutive_completed'] = consecutive_completed
            stats['consecutive_incomplete'] = consecutive_incomplete
            
            return stats
            
        except Exception as e:
            logger.error(f"Errore recupero stats guerra: {e}")
            return {'wars_played': 0, 'wars_completed': 0, 'total_attacks': 0, 'consecutive_completed': 0}
        finally:
            conn.close()
    
    def add_warning(self, player_tag: str, reason: str, issued_by: str = "System") -> bool:
        """Aggiunge un richiamo/ammonizione a un giocatore"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO warnings (player_tag, reason, issued_by)
                VALUES (?, ?, ?)
            ''', (player_tag, reason, issued_by))
            
            conn.commit()
            logger.info(f"Richiamo aggiunto per {player_tag}: {reason}")
            return True
            
        except Exception as e:
            logger.error(f"Errore aggiunta richiamo: {e}")
            return False
        finally:
            conn.close()
    
    def get_warnings(self, player_tag: str) -> List[Dict]:
        """Recupera tutti i richiami di un giocatore"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT id, reason, issued_by, timestamp, resolved
                FROM warnings
                WHERE player_tag = ?
                ORDER BY timestamp DESC
            ''', (player_tag,))
            
            warnings = []
            for row in cursor.fetchall():
                warnings.append({
                    'id': row[0],
                    'reason': row[1],
                    'issued_by': row[2],
                    'timestamp': row[3],
                    'resolved': row[4]
                })
            
            return warnings
            
        except Exception as e:
            logger.error(f"Errore recupero richiami: {e}")
            return []
        finally:
            conn.close()
    
    def record_role_change(self, player_tag: str, old_role: str, new_role: str, reason: str, automatic: bool = False):
        """Registra un cambio ruolo (promozione/retrocessione)"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            # Aggiorna ruolo attuale
            cursor.execute('''
                UPDATE members SET role = ?, last_active = ?
                WHERE player_tag = ?
            ''', (new_role, datetime.now(), player_tag))
            
            # Registra nel log
            cursor.execute('''
                INSERT INTO role_changes (player_tag, old_role, new_role, reason, automatic)
                VALUES (?, ?, ?, ?, ?)
            ''', (player_tag, old_role, new_role, reason, automatic))
            
            conn.commit()
            logger.info(f"Cambio ruolo: {player_tag} da {old_role} a {new_role}")
            return True
            
        except Exception as e:
            logger.error(f"Errore registrazione cambio ruolo: {e}")
            return False
        finally:
            conn.close()
    
    def add_suspicious_activity(self, player_tag: str, activity_type: str, description: str, severity: str = "medium"):
        """Registra un'attività sospetta"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                INSERT INTO suspicious_activities (player_tag, activity_type, description, severity)
                VALUES (?, ?, ?, ?)
            ''', (player_tag, activity_type, description, severity))
            
            conn.commit()
            logger.warning(f"Attività sospetta registrata per {player_tag}: {activity_type}")
            return True
            
        except Exception as e:
            logger.error(f"Errore registrazione attività sospetta: {e}")
            return False
        finally:
            conn.close()
    
    def get_recent_suspicious_activities(self, limit: int = 10) -> List[Dict]:
        """Recupera le ultime attività sospette non revisionate"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('''
                SELECT sa.id, sa.player_tag, m.player_name, sa.activity_type, 
                       sa.description, sa.severity, sa.timestamp
                FROM suspicious_activities sa
                LEFT JOIN members m ON sa.player_tag = m.player_tag
                WHERE sa.reviewed = 0
                ORDER BY sa.timestamp DESC
                LIMIT ?
            ''', (limit,))
            
            activities = []
            for row in cursor.fetchall():
                activities.append({
                    'id': row[0],
                    'player_tag': row[1],
                    'player_name': row[2],
                    'activity_type': row[3],
                    'description': row[4],
                    'severity': row[5],
                    'timestamp': row[6]
                })
            
            return activities
            
        except Exception as e:
            logger.error(f"Errore recupero attività sospette: {e}")
            return []
        finally:
            conn.close()
    
    def mark_activity_reviewed(self, activity_id: int):
        """Segna un'attività sospetta come revisionata"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        
        try:
            cursor.execute('UPDATE suspicious_activities SET reviewed = 1 WHERE id = ?', (activity_id,))
            conn.commit()
            return True
        except Exception as e:
            logger.error(f"Errore marcatura attività: {e}")
            return False
        finally:
            conn.close()
    
    def sync_members_from_clan(self, clan_members: List[Dict]):
        """Sincronizza i membri del clan dal API"""
        for member in clan_members:
            tag = member.get('tag')
            name = member.get('name')
            role = member.get('role', 'Member')
            
            # Aggiungi o aggiorna nel database
            existing = self.get_telegram_username(tag)
            self.add_member(tag, name, existing, role)
        
        logger.info(f"Sincronizzati {len(clan_members)} membri dal clan")
