"""
Rules Engine - Motore per regole automatiche di promozione/retrocessione
"""

import logging
from typing import Dict, List, Tuple

logger = logging.getLogger(__name__)


class RulesEngine:
    """Gestisce le regole automatiche per promozioni, retrocessioni e richiami"""
    
    def __init__(self, db_manager, config: Dict):
        self.db = db_manager
        self.config = config
        
        # Soglie configurazione
        self.consecutive_wars_for_promotion = config.get('consecutive_wars_for_promotion', 2)
        self.consecutive_wars_for_demotion = config.get('consecutive_wars_for_demotion', 2)
        self.attack_ships_allowed = config.get('attack_ships_allowed', False)
    
    def check_promotions(self) -> List[Dict]:
        """
        Controlla tutti i giocatori per promozioni automatiche
        Restituisce lista di promozioni effettuate
        """
        promotions = []
        players = self.db.get_all_players()
        
        for player in players:
            tag = player['player_tag']
            name = player['player_name']
            current_role = player['role']
            
            # Recupera statistiche
            stats = self.db.get_player_war_stats(tag)
            consecutive = stats.get('consecutive_completed', 0)
            
            # Verifica se merita promozione
            if consecutive >= self.consecutive_wars_for_promotion:
                # Determina nuovo ruolo
                new_role = self._get_next_role(current_role, 'promote')
                
                if new_role and new_role != current_role:
                    success = self.db.record_role_change(
                        player_tag=tag,
                        old_role=current_role,
                        new_role=new_role,
                        reason=f"Completato {consecutive} guerre consecutive",
                        automatic=True
                    )
                    
                    if success:
                        promotions.append({
                            'player_tag': tag,
                            'player_name': name,
                            'old_role': current_role,
                            'new_role': new_role,
                            'reason': f"{consecutive} guerre consecutive completate"
                        })
                        
                        logger.info(f"Promozione automatica: {name} da {current_role} a {new_role}")
        
        return promotions
    
    def check_demotions(self, incomplete_players: List[Dict]) -> List[Dict]:
        """
        Controlla retrocessioni per giocatori che non completano
        Parametro: lista di giocatori incompleti nella guerra corrente
        Restituisce lista di retrocessioni effettuate
        """
        demotions = []
        
        for player_data in incomplete_players:
            tag = player_data['tag']
            name = player_data['name']
            
            # Recupera info dal database
            player_info = None
            players = self.db.get_all_players()
            for p in players:
                if p['player_tag'] == tag:
                    player_info = p
                    break
            
            if not player_info:
                continue
            
            current_role = player_info['role']
            stats = self.db.get_player_war_stats(tag)
            consecutive_incomplete = stats.get('consecutive_incomplete', 0)
            
            # Verifica se merita retrocessione
            if consecutive_incomplete >= self.consecutive_wars_for_demotion:
                # Determina nuovo ruolo
                new_role = self._get_next_role(current_role, 'demote')
                
                if new_role and new_role != current_role:
                    success = self.db.record_role_change(
                        player_tag=tag,
                        old_role=current_role,
                        new_role=new_role,
                        reason=f"Mancato {consecutive_incomplete} guerre consecutive",
                        automatic=True
                    )
                    
                    if success:
                        demotions.append({
                            'player_tag': tag,
                            'player_name': name,
                            'old_role': current_role,
                            'new_role': new_role,
                            'reason': f"{consecutive_incomplete} guerre consecutive non completate"
                        })
                        
                        logger.warning(f"Retrocessione automatica: {name} da {current_role} a {new_role}")
        
        return demotions
    
    def detect_suspicious_behavior(self, war_data: Dict) -> List[Dict]:
        """
        Rileva comportamenti sospetti nella guerra
        Restituisce lista di attività sospette
        """
        suspicious = []
        
        clan = war_data.get('clan', {})
        members = clan.get('members', [])
        
        for member in members:
            tag = member.get('tag')
            name = member.get('name')
            cards = member.get('cards', [])
            
            # Controlla attacco navi (se vietato)
            if not self.attack_ships_allowed:
                for card in cards:
                    attack_kind = card.get('attackKind', '')
                    if 'ship' in attack_kind.lower():
                        # Registra attività sospetta
                        self.db.add_suspicious_activity(
                            player_tag=tag,
                            activity_type='ship_attack',
                            description=f"Ha attaccato la nave avversaria (vietato)",
                            severity='high'
                        )
                        
                        # Aggiungi anche richiamo automatico
                        self.db.add_warning(
                            player_tag=tag,
                            reason="Attacco nave avversaria (vietato dalle regole)",
                            issued_by="System-Auto"
                        )
                        
                        suspicious.append({
                            'player_tag': tag,
                            'player_name': name,
                            'type': 'ship_attack',
                            'description': 'Attacco nave avversaria',
                            'severity': 'high'
                        })
                        
                        logger.warning(f"Comportamento sospetto: {name} - attacco nave")
            
            # Controlla pattern strani (es. tutti gli attacchi nello stesso minuto)
            if len(cards) >= 2:
                timestamps = [card.get('startTime', '') for card in cards]
                
                # Se entrambi gli attacchi sono stati fatti allo stesso secondo
                if len(set(timestamps)) == 1 and timestamps[0]:
                    self.db.add_suspicious_activity(
                        player_tag=tag,
                        activity_type='instant_attacks',
                        description=f"Attacchi simultanei sospetti ({len(cards)} attacchi)",
                        severity='medium'
                    )
                    
                    suspicious.append({
                        'player_tag': tag,
                        'player_name': name,
                        'type': 'instant_attacks',
                        'description': 'Attacchi simultanei sospetti',
                        'severity': 'medium'
                    })
            
            # Controlla se ha fatto solo 1 attacco (potrebbe essere stato AFK)
            if len(cards) == 1:
                # Non è necessariamente sospetto, ma lo tracciamo
                pass
        
        return suspicious
    
    def promote_player(self, player_tag: str) -> Tuple[bool, str]:
        """Promuove manualmente un giocatore"""
        players = self.db.get_all_players()
        player = None
        
        for p in players:
            if p['player_tag'] == player_tag:
                player = p
                break
        
        if not player:
            return False, "Giocatore non trovato"
        
        current_role = player['role']
        new_role = self._get_next_role(current_role, 'promote')
        
        if not new_role or new_role == current_role:
            return False, "Nessuna promozione disponibile"
        
        success = self.db.record_role_change(
            player_tag=player_tag,
            old_role=current_role,
            new_role=new_role,
            reason="Promozione manuale",
            automatic=False
        )
        
        if success:
            return True, f"{player['player_name']} promosso da {current_role} a {new_role}"
        else:
            return False, "Errore nella promozione"
    
    def demote_player(self, player_tag: str) -> Tuple[bool, str]:
        """Retrocede manualmente un giocatore"""
        players = self.db.get_all_players()
        player = None
        
        for p in players:
            if p['player_tag'] == player_tag:
                player = p
                break
        
        if not player:
            return False, "Giocatore non trovato"
        
        current_role = player['role']
        new_role = self._get_next_role(current_role, 'demote')
        
        if not new_role or new_role == current_role:
            return False, "Nessuna retrocessione disponibile"
        
        success = self.db.record_role_change(
            player_tag=player_tag,
            old_role=current_role,
            new_role=new_role,
            reason="Retrocessione manuale",
            automatic=False
        )
        
        if success:
            return True, f"{player['player_name']} retrocesso da {current_role} a {new_role}"
        else:
            return False, "Errore nella retrocessione"
    
    def _get_next_role(self, current_role: str, direction: str) -> str:
        """
        Determina il prossimo ruolo in base alla direzione
        direction: 'promote' o 'demote'
        """
        role_hierarchy = [
            'Member',      # Base
            'Elder',       # Secondo livello
            'Co-Leader',   # Terzo livello
            'Leader'       # Massimo
        ]
        
        try:
            current_index = role_hierarchy.index(current_role)
        except ValueError:
            # Ruolo non riconosciuto, tratta come Member
            current_index = 0
        
        if direction == 'promote':
            next_index = min(current_index + 1, len(role_hierarchy) - 1)
        else:  # demote
            next_index = max(current_index - 1, 0)
        
        return role_hierarchy[next_index]
    
    def warn_player(self, player_tag: str, reason: str) -> bool:
        """Aggiunge un richiamo a un giocatore"""
        return self.db.add_warning(player_tag, reason, issued_by="Manual")
    
    def get_player_violations(self, player_tag: str) -> Dict:
        """Recupera tutte le violazioni di un giocatore"""
        warnings = self.db.get_warnings(player_tag)
        stats = self.db.get_player_war_stats(player_tag)
        
        # Recupera attività sospette
        suspicious = []
        all_suspicious = self.db.get_recent_suspicious_activities(limit=100)
        for activity in all_suspicious:
            if activity['player_tag'] == player_tag:
                suspicious.append(activity)
        
        return {
            'warnings': warnings,
            'suspicious_activities': suspicious,
            'war_stats': stats
        }
