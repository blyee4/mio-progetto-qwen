"""
Notification Manager - Gestione notifiche Telegram
"""

import logging
from typing import Optional
from telegram import Bot

logger = logging.getLogger(__name__)


class NotificationManager:
    """Gestisce l'invio di notifiche Telegram"""
    
    def __init__(self, bot_token: str, chat_id: str):
        self.bot_token = bot_token
        self.chat_id = chat_id
        self.bot = Bot(token=bot_token)
    
    async def send_message(self, message: str, parse_mode: str = 'HTML'):
        """Invia un messaggio generico al canale/gruppo"""
        try:
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode=parse_mode
            )
            logger.info("Messaggio inviato con successo")
            return True
        except Exception as e:
            logger.error(f"Errore invio messaggio: {e}")
            return False
    
    async def send_war_report(self, incomplete_players: list, war_state: str):
        """Invia report guerra con giocatori incompleti"""
        
        if not incomplete_players:
            message = """
✅ *Report Guerra*

Tutti i giocatori hanno completato gli attacchi!
Ottimo lavoro squadra! 🎉
            """
        else:
            message = "⚠️ *REPORT GUERRA - ATTENZIONE*\n\n"
            message += f"Stato guerra: *{war_state}*\n\n"
            message += "❌ *Giocatori che NON hanno completato:*\n\n"
            
            for player in incomplete_players:
                name = player.get('name', 'Unknown')
                tag = player.get('tag', '#Unknown')
                attacks = player.get('attacks', 0)
                
                # Recupera username Telegram se disponibile
                # (questo richiederebbe accesso al database, semplificato qui)
                
                message += f"• {name} ({tag}): {attacks}/2 attacchi\n"
            
            message += "\n⏰ *Completate entro le 21:00 di domani!*"
            message += "\n\n📜 Ricordate: 2 guerre consecutive incomplete = retrocessione automatica"
        
        return await self.send_message(message, parse_mode='Markdown')
    
    async def send_promotion_notification(self, player_tag: str):
        """Notifica promozione di un giocatore"""
        # Recupera info giocatore dal database (semplificato)
        message = f"""
🎉 *PROMOZIONE!*

Un giocatore è stato promosso per merito!

✅ Ha completato tutte le guerre consecutive
📈 Continua così!

Tag: `{player_tag}`
        """
        return await self.send_message(message, parse_mode='Markdown')
    
    async def send_demotion_notification(self, player_tag: str):
        """Notifica retrocessione di un giocatore"""
        message = f"""
⬇️ *RECESSIONE*

Un giocatore è stato retrocesso automaticamente.

❌ Non ha completato le guerre richieste
📉 Leggete le regole del clan

Tag: `{player_tag}`
        """
        return await self.send_message(message, parse_mode='Markdown')
    
    async def send_warning_notification(self, player_tag: str, reason: str):
        """Invia notifica di richiamo"""
        message = f"""
⚠️ *RICHIAMO UFFICIALE*

Giocatore: `{player_tag}`
Motivo: {reason}

Questo è un richiamo ufficiale del clan.
Altri richiami potrebbero portare a retrocessione o espulsione.
        """
        return await self.send_message(message, parse_mode='Markdown')
    
    async def send_suspicious_alert(self, suspicious_activities: list):
        """Invia alert per comportamenti sospetti"""
        if not suspicious_activities:
            return
        
        message = "🚨 *ALLERTA COMPORTAMENTI SOSPETTI*\n\n"
        message += "Sono stati rilevati i seguenti comportamenti anomali:\n\n"
        
        for activity in suspicious_activities:
            name = activity.get('player_name', 'Unknown')
            tag = activity.get('player_tag', '#Unknown')
            act_type = activity.get('type', 'unknown')
            description = activity.get('description', '')
            severity = activity.get('severity', 'medium')
            
            emoji = "🔴" if severity == 'high' else "🟡"
            message += f"{emoji} *{name}* ({tag})\n"
            message += f"   Tipo: {act_type}\n"
            message += f"   Descrizione: {description}\n\n"
        
        message += "👁️ *Visionare manualmente per prendere provvedimenti*"
        
        return await self.send_message(message, parse_mode='Markdown')
    
    async def send_daily_reminder(self):
        """Invia promemoria giornaliero prima della scadenza"""
        message = """
⏰ *PROMEMORIA GUERRA*

Mancano poche ore alla scadenza degli attacchi!

📋 Regole rapide:
• Completate TUTTI gli attacchi (di solito 2)
• Non attaccate le NAVI avversarie
• Deadline: 21:00

✅ 0 mazzi disponibili = avete finito
⏳ 1+ mazzi disponibili = dovete ancora attaccare

Buona fortuna! 🎮
        """
        return await self.send_message(message, parse_mode='Markdown')
    
    async def send_welcome_message(self, player_name: str, player_tag: str):
        """Messaggio di benvenuto per nuovo membro"""
        message = f"""
👋 *Benvenuto nel clan, {player_name}!*

Tag: `{player_tag}`

📜 *Regole principali:*
1. Completare sempre tutti gli attacchi in guerra
2. Non attaccare le navi avversarie
3. Essere attivi e comunicare

🔗 Collega il tuo Telegram:
Usa /link <tuo_username> per associare il tuo account

Buon divertimento! 🎮
        """
        return await self.send_message(message, parse_mode='Markdown')
    
    async def send_stats_summary(self, stats: dict):
        """Invia riassunto statistiche settimanali/mensili"""
        message = "📊 *RIEPILOGO STATISTICHE*\n\n"
        
        if 'total_wars' in stats:
            message += f"Guerre totali: {stats['total_wars']}\n"
        if 'completion_rate' in stats:
            message += f"Percentuale completamento: {stats['completion_rate']:.1f}%\n"
        if 'top_players' in stats:
            message += "\n🏆 *Top Player:*\n"
            for player in stats['top_players'][:5]:
                message += f"• {player['name']}: {player['completed']}/{player['total']} guerre\n"
        
        if 'needs_improvement' in stats:
            message += "\n⚠️ *Da migliorare:*\n"
            for player in stats['needs_improvement'][:5]:
                message += f"• {player['name']}: {player['completed']}/{player['total']} guerre\n"
        
        return await self.send_message(message, parse_mode='Markdown')
