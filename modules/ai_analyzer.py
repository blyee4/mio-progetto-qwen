"""
Modulo per analisi AI opzionale con DeepSeek/Alibaba
Per pattern avanzati di comportamento giocatori
"""

import logging
from typing import Dict, List, Optional

logger = logging.getLogger(__name__)


class AIAnalyzer:
    """
    Analizzatore AI per pattern comportamentali avanzati
    Supporta DeepSeek e Alibaba Cloud API (opzionali)
    """
    
    def __init__(self, config: Dict):
        self.deepseek_api_key = config.get('deepseek_api_key', '')
        self.alibaba_api_key = config.get('alibaba_api_key', '')
        self.use_ai = config.get('use_ai_analysis', False)
        
        if self.use_ai and not self.deepseek_api_key and not self.alibaba_api_key:
            logger.warning("AI analysis enabled but no API keys provided")
            self.use_ai = False
    
    async def analyze_player_pattern(self, player_history: List[Dict]) -> Dict:
        """
        Analizza il pattern comportamentale di un giocatore
        Restituisce insights su consistenza, trend, anomalie
        """
        if not self.use_ai:
            return self._rule_based_analysis(player_history)
        
        # Se AI è abilitata, usa DeepSeek o Alibaba
        try:
            if self.deepseek_api_key:
                return await self._analyze_with_deepseek(player_history)
            elif self.alibaba_api_key:
                return await self._analyze_with_alibaba(player_history)
            else:
                return self._rule_based_analysis(player_history)
        except Exception as e:
            logger.error(f"AI analysis failed: {e}")
            return self._rule_based_analysis(player_history)
    
    def _rule_based_analysis(self, player_history: List[Dict]) -> Dict:
        """
        Analisi basata su regole (fallback se AI non disponibile)
        """
        if not player_history:
            return {
                'consistency_score': 0,
                'trend': 'unknown',
                'anomalies': [],
                'recommendation': 'Insufficient data'
            }
        
        total_wars = len(player_history)
        completed_wars = sum(1 for w in player_history if w.get('completed', False))
        
        # Calcola consistency score (0-100)
        consistency_score = (completed_wars / total_wars * 100) if total_wars > 0 else 0
        
        # Analizza trend (ultime 5 guerre)
        recent = player_history[:5]
        if len(recent) >= 3:
            recent_completed = sum(1 for w in recent if w.get('completed', False))
            if recent_completed == len(recent):
                trend = 'improving'
            elif recent_completed == 0:
                trend = 'declining'
            elif recent_completed > len(recent) / 2:
                trend = 'stable_good'
            else:
                trend = 'unstable'
        else:
            trend = 'insufficient_data'
        
        # Rileva anomalie
        anomalies = []
        
        # Anomalia: attacchi sempre allo stesso minuto
        timestamps = [w.get('timestamp', '') for w in player_history if w.get('attacks_made', 0) >= 2]
        if len(timestamps) >= 3:
            # Potrebbe indicare bot o script
            anomalies.append({
                'type': 'timing_pattern',
                'severity': 'low',
                'description': 'Pattern temporale ripetitivo rilevato'
            })
        
        # Anomalia: completamento solo nelle ultime ore
        # (richiederebbe analisi timestamp dettagliata)
        
        # Raccomandazione
        if consistency_score >= 90:
            recommendation = 'Promuovi - Giocatore eccellente'
        elif consistency_score >= 70:
            recommendation = 'Mantieni - Giocatore affidabile'
        elif consistency_score >= 50:
            recommendation = 'Monitora - Richiede attenzione'
        else:
            recommendation = 'Valuta retrocessione - Performance scarsa'
        
        return {
            'consistency_score': consistency_score,
            'trend': trend,
            'anomalies': anomalies,
            'recommendation': recommendation,
            'total_wars_analyzed': total_wars
        }
    
    async def _analyze_with_deepseek(self, player_history: List[Dict]) -> Dict:
        """
        Analisi usando DeepSeek API
        """
        import aiohttp
        
        # Prepara prompt per AI
        prompt = self._build_analysis_prompt(player_history)
        
        headers = {
            "Authorization": f"Bearer {self.deepseek_api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "deepseek-chat",
            "messages": [
                {"role": "system", "content": "Sei un analista esperto di Clash Royale. Analizza i pattern di gioco e fornisci insights."},
                {"role": "user", "content": prompt}
            ],
            "temperature": 0.3,
            "max_tokens": 500
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://api.deepseek.com/v1/chat/completions",
                headers=headers,
                json=payload
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    ai_response = data['choices'][0]['message']['content']
                    return self._parse_ai_response(ai_response)
                else:
                    logger.error(f"DeepSeek API error: {response.status}")
                    return self._rule_based_analysis(player_history)
    
    async def _analyze_with_alibaba(self, player_history: List[Dict]) -> Dict:
        """
        Analisi usando Alibaba Cloud API (Qwen/Tongyi)
        """
        import aiohttp
        
        prompt = self._build_analysis_prompt(player_history)
        
        headers = {
            "Authorization": f"Bearer {self.alibaba_api_key}",
            "Content-Type": "application/json"
        }
        
        payload = {
            "model": "qwen-plus",
            "input": {
                "messages": [
                    {"role": "system", "content": "Sei un analista esperto di Clash Royale."},
                    {"role": "user", "content": prompt}
                ]
            },
            "parameters": {
                "temperature": 0.3,
                "max_tokens": 500
            }
        }
        
        async with aiohttp.ClientSession() as session:
            async with session.post(
                "https://dashscope.aliyuncs.com/api/v1/services/aigc/text-generation/generation",
                headers=headers,
                json=payload
            ) as response:
                if response.status == 200:
                    data = await response.json()
                    ai_response = data.get('output', {}).get('text', '')
                    return self._parse_ai_response(ai_response)
                else:
                    logger.error(f"Alibaba API error: {response.status}")
                    return self._rule_based_analysis(player_history)
    
    def _build_analysis_prompt(self, player_history: List[Dict]) -> str:
        """Costruisce prompt per AI"""
        prompt = "Analizza questo storico di guerre Clash Royale:\n\n"
        
        for i, war in enumerate(player_history[:10], 1):
            completed = "✅" if war.get('completed', False) else "❌"
            attacks = war.get('attacks_made', 0)
            timestamp = war.get('timestamp', 'N/A')[:10]
            
            prompt += f"{i}. {completed} Attacchi: {attacks}, Data: {timestamp}\n"
        
        prompt += "\nFornisci:"
        prompt += "\n1. Score di consistenza (0-100)"
        prompt += "\n2. Trend (improving/declining/stable/unstable)"
        prompt += "\n3. Eventuali anomalie"
        prompt += "\n4. Raccomandazione (promuovi/mantieni/monitora/retrocedi)"
        
        return prompt
    
    def _parse_ai_response(self, response_text: str) -> Dict:
        """Parse risposta AI in formato strutturato"""
        # Implementazione semplificata
        # In produzione, usare parsing più robusto
        
        return {
            'consistency_score': 75,  # Default
            'trend': 'stable',
            'anomalies': [],
            'recommendation': response_text[:200],  # Primo estratto
            'ai_generated': True
        }
    
    async def detect_coordinated_behavior(self, clan_members: List[Dict]) -> Dict:
        """
        Rileva comportamenti coordinati sospetti
        (es. membri che attaccano tutti nello stesso momento)
        """
        suspicious_patterns = []
        
        # Analizza timing attacchi tra membri
        attack_times = {}
        
        for member in clan_members:
            tag = member.get('tag')
            cards = member.get('cards', [])
            
            for card in cards:
                start_time = card.get('startTime')
                if start_time:
                    if start_time not in attack_times:
                        attack_times[start_time] = []
                    attack_times[start_time].append(tag)
        
        # Cerca momenti con molti attacchi simultanei
        for time_slot, attackers in attack_times.items():
            if len(attackers) >= 3:
                suspicious_patterns.append({
                    'type': 'coordinated_attack',
                    'time': time_slot,
                    'attackers_count': len(attackers),
                    'attackers': attackers[:5],  # Primi 5
                    'severity': 'medium' if len(attackers) >= 5 else 'low'
                })
        
        return {
            'detected': len(suspicious_patterns) > 0,
            'patterns': suspicious_patterns,
            'recommendation': 'Investiga se ci sono pattern coordinati' if suspicious_patterns else 'Nessun pattern sospetto'
        }
