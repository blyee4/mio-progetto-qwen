"""
Clash Royale API Client
Gestione chiamate alle API ufficiali di Clash Royale
"""

import aiohttp
import logging
from typing import Optional, Dict, List

logger = logging.getLogger(__name__)


class ClashRoyaleAPI:
    """Client per le API ufficiali di Clash Royale"""
    
    BASE_URL = "https://api.clashroyale.com/v1"
    
    def __init__(self, api_key: str):
        self.api_key = api_key
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Accept": "application/json"
        }
    
    async def _make_request(self, endpoint: str, params: Optional[Dict] = None) -> Optional[Dict]:
        """Esegue una richiesta HTTP alle API"""
        url = f"{self.BASE_URL}{endpoint}"
        
        try:
            async with aiohttp.ClientSession(headers=self.headers) as session:
                async with session.get(url, params=params) as response:
                    if response.status == 200:
                        return await response.json()
                    elif response.status == 403:
                        logger.error("API Key non valida o permessi insufficienti")
                        return None
                    elif response.status == 404:
                        logger.warning(f"Risorsa non trovata: {endpoint}")
                        return None
                    elif response.status == 429:
                        logger.warning("Rate limit raggiunto")
                        return None
                    else:
                        logger.error(f"Errore API: {response.status}")
                        return None
                        
        except aiohttp.ClientError as e:
            logger.error(f"Errore di connessione: {e}")
            return None
        except Exception as e:
            logger.error(f"Errore imprevisto: {e}")
            return None
    
    async def get_clan(self, clan_tag: str) -> Optional[Dict]:
        """Recupera informazioni sul clan"""
        # Rimuovi # e codifica URL
        clan_tag = clan_tag.replace('#', '')
        endpoint = f"/clans/%23{clan_tag}"
        
        return await self._make_request(endpoint)
    
    async def get_clan_members(self, clan_tag: str) -> List[Dict]:
        """Recupera la lista dei membri del clan"""
        clan_tag = clan_tag.replace('#', '')
        endpoint = f"/clans/%23{clan_tag}/members"
        
        data = await self._make_request(endpoint)
        if data and 'items' in data:
            return data['items']
        return []
    
    async def get_current_war(self, clan_tag: str) -> Optional[Dict]:
        """Recupera la guerra corrente del clan"""
        clan_tag = clan_tag.replace('#', '')
        endpoint = f"/clans/%23{clan_tag}/currentwar"
        
        return await self._make_request(endpoint)
    
    async def get_war_log(self, clan_tag: str, limit: int = 10) -> List[Dict]:
        """Recupera lo storico delle guerre"""
        clan_tag = clan_tag.replace('#', '')
        endpoint = f"/clans/%23{clan_tag}/warlog"
        params = {'limit': limit}
        
        data = await self._make_request(endpoint, params)
        if data and 'items' in data:
            return data['items']
        return []
    
    async def get_player(self, player_tag: str) -> Optional[Dict]:
        """Recupera informazioni su un giocatore"""
        player_tag = player_tag.replace('#', '')
        endpoint = f"/players/%23{player_tag}"
        
        return await self._make_request(endpoint)
    
    async def is_player_in_clan(self, player_tag: str, clan_tag: str) -> bool:
        """Verifica se un giocatore è nel clan"""
        player_data = await self.get_player(player_tag)
        
        if not player_data:
            return False
        
        clan = player_data.get('clan', {})
        return clan.get('tag', '').replace('#', '') == clan_tag.replace('#', '')
    
    def parse_war_attacks(self, war_data: Dict) -> Dict:
        """
        Analizza gli attacchi nella guerra
        Restituisce dizionario con info attacchi per ogni membro
        """
        attacks_info = {}
        
        clan = war_data.get('clan', {})
        members = clan.get('members', [])
        
        for member in members:
            tag = member.get('tag')
            name = member.get('name')
            cards = member.get('cards', [])
            
            # Conta attacchi
            num_attacks = len(cards)
            
            # Verifica se ha attaccato navi (ship)
            ships_attacked = False
            for card in cards:
                attack_kind = card.get('attackKind', '')
                if 'ship' in attack_kind.lower():
                    ships_attacked = True
                    break
            
            attacks_info[tag] = {
                'name': name,
                'attacks_made': num_attacks,
                'attacks_expected': 2,  # Standard Clan War League
                'completed': num_attacks >= 2,
                'ships_attacked': ships_attacked,
                'cards': cards
            }
        
        return attacks_info
    
    async def check_war_completion(self, clan_tag: str) -> Dict:
        """
        Controlla lo stato di completamento della guerra
        Restituisce statistiche dettagliate
        """
        war_data = await self.get_current_war(clan_tag)
        
        if not war_data:
            return {'error': 'No war found'}
        
        attacks_info = self.parse_war_attacks(war_data)
        
        total_players = len(attacks_info)
        completed_players = sum(1 for p in attacks_info.values() if p['completed'])
        incomplete_players = total_players - completed_players
        
        ships_violations = sum(1 for p in attacks_info.values() if p['ships_attacked'])
        
        return {
            'war_state': war_data.get('state'),
            'total_players': total_players,
            'completed_players': completed_players,
            'incomplete_players': incomplete_players,
            'completion_rate': (completed_players / total_players * 100) if total_players > 0 else 0,
            'ships_violations': ships_violations,
            'players_details': attacks_info
        }
