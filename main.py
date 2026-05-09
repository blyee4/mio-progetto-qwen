#!/usr/bin/env python3
"""
Clash Royale Clan War Manager - Main Bot
Gestione automatica guerre clan con notifiche Telegram
"""

import asyncio
import logging
import yaml
from datetime import datetime
from pathlib import Path

from telegram import Update, Bot
from telegram.ext import Application, CommandHandler, ContextTypes

from modules.database import DatabaseManager
from modules.clash_api import ClashRoyaleAPI
from modules.war_tracker import WarTracker
from modules.rules_engine import RulesEngine
from modules.notifications import NotificationManager

# Configurazione logging
logging.basicConfig(
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    level=logging.INFO,
    handlers=[
        logging.FileHandler('data/bot.log'),
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)


class ClanWarBot:
    """Bot principale per la gestione delle guerre del clan"""
    
    def __init__(self, config_path: str = "config/config.yaml"):
        self.config = self.load_config(config_path)
        self.db = DatabaseManager(self.config['database_path'])
        self.clash_api = ClashRoyaleAPI(self.config['clash_royale_api_key'])
        self.war_tracker = WarTracker(self.db)
        self.rules_engine = RulesEngine(self.db, self.config)
        self.notification_manager = NotificationManager(
            self.config['telegram_bot_token'],
            self.config['telegram_chat_id']
        )
        self.bot = None
        self.application = None
        
    def load_config(self, config_path: str) -> dict:
        """Carica configurazione da file YAML"""
        with open(config_path, 'r', encoding='utf-8') as f:
            return yaml.safe_load(f)
    
    async def initialize(self):
        """Inizializza il bot e l'applicazione Telegram"""
        self.bot = Bot(token=self.config['telegram_bot_token'])
        
        self.application = Application.builder().token(
            self.config['telegram_bot_token']
        ).build()
        
        # Registra comandi
        self.application.add_handler(CommandHandler("start", self.cmd_start))
        self.application.add_handler(CommandHandler("status", self.cmd_status))
        self.application.add_handler(CommandHandler("war", self.cmd_war))
        self.application.add_handler(CommandHandler("players", self.cmd_players))
        self.application.add_handler(CommandHandler("rules", self.cmd_rules))
        self.application.add_handler(CommandHandler("promote", self.cmd_promote))
        self.application.add_handler(CommandHandler("demote", self.cmd_demote))
        self.application.add_handler(CommandHandler("warn", self.cmd_warn))
        
        logger.info("Bot inizializzato con successo")
    
    async def cmd_start(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /start"""
        welcome_msg = """
🏆 *Clash Royale Clan War Manager*

Benvenuto! Sono il bot per la gestione delle guerre del clan.

*Comandi disponibili:*
/status - Stato attuale della guerra
/war - Dettagli guerra in corso
/players - Lista membri e loro status
/rules - Regole del clan
/promote - Promuovi giocatore
/demote - Retrocedi giocatore
/warn - Richiama giocatore

*Schedulazione automatica:*
Ogni giorno alle 21:00 riceverai un report sui giocatori che non hanno attaccato.
        """
        await update.message.reply_text(welcome_msg, parse_mode='Markdown')
    
    async def cmd_status(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /status - Mostra stato guerra corrente"""
        try:
            war_data = await self.clash_api.get_current_war(self.config['clan_tag'])
            
            if not war_data:
                await update.message.reply_text("❌ Nessuna guerra in corso")
                return
            
            state = war_data.get('state', 'unknown')
            start_time = war_data.get('startTime', '')
            end_time = war_data.get('endTime', '')
            
            msg = f"⚔️ *Stato Guerra*\n\n"
            msg += f"Stato: *{state}*\n"
            msg += f"Inizio: {start_time}\n"
            msg += f"Fine: {end_time}\n"
            
            # Statistiche attacchi
            total_attacks = 0
            completed_players = 0
            
            for member in war_data.get('clan', {}).get('members', []):
                attacks = member.get('cards', [])
                num_attacks = len(attacks)
                total_attacks += num_attacks
                
                if num_attacks >= 2:  # Assume 2 attacchi max per player
                    completed_players += 1
            
            msg += f"\n📊 *Statistiche:*\n"
            msg += f"Attacchi totali: {total_attacks}\n"
            msg += f"Giocatori completi: {completed_players}\n"
            
            await update.message.reply_text(msg, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Errore comando /status: {e}")
            await update.message.reply_text(f"❌ Errore nel recupero stato: {str(e)}")
    
    async def cmd_war(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /war - Dettagli guerra"""
        try:
            war_data = await self.clash_api.get_current_war(self.config['clan_tag'])
            
            if not war_data:
                await update.message.reply_text("❌ Nessuna guerra in corso")
                return
            
            msg = "⚔️ *Dettagli Guerra*\n\n"
            
            # Clan info
            clan = war_data.get('clan', {})
            msg += f"🏰 *{clan.get('name', 'N/A')}*\n"
            msg += f"Attacchi disponibili: {clan.get('attacksWon', 0)}\n\n"
            
            # Opponent info
            opponent = war_data.get('opponent', {})
            msg += f"👿 *{opponent.get('name', 'N/A')}*\n"
            msg += f"Attacchi disponibili: {opponent.get('attacksWon', 0)}\n\n"
            
            # Member performance
            msg += "*Performance Membri:*\n"
            for member in clan.get('members', []):
                tag = member.get('tag', '#Unknown')
                name = member.get('name', 'Unknown')
                attacks = len(member.get('cards', []))
                
                # Recupera username Telegram se mappato
                tg_user = self.db.get_telegram_username(tag)
                if tg_user:
                    name += f" (@{tg_user})"
                
                status = "✅" if attacks >= 2 else "⏳" if attacks == 1 else "❌"
                msg += f"{status} {name}: {attacks}/2 attacchi\n"
            
            await update.message.reply_text(msg, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Errore comando /war: {e}")
            await update.message.reply_text(f"❌ Errore: {str(e)}")
    
    async def cmd_players(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /players - Lista giocatori con status"""
        try:
            players = self.db.get_all_players()
            
            if not players:
                await update.message.reply_text("❌ Nessun giocatore nel database")
                return
            
            msg = "👥 *Membri del Clan*\n\n"
            
            for player in players:
                tag = player['player_tag']
                name = player['player_name']
                tg_username = player.get('telegram_username', 'Non collegato')
                role = player.get('role', 'Member')
                
                # Stats ultime guerre
                stats = self.db.get_player_war_stats(tag)
                wars_played = stats.get('wars_played', 0)
                wars_completed = stats.get('wars_completed', 0)
                consecutive = stats.get('consecutive_completed', 0)
                
                msg += f"🔹 *{name}* ({tag})\n"
                msg += f"   Telegram: @{tg_username}\n" if tg_username != 'Non collegato' else ""
                msg += f"   Ruolo: {role}\n"
                msg += f"   Guerre: {wars_completed}/{wars_played} completate\n"
                msg += f"   Serie positiva: {consecutive}\n\n"
            
            await update.message.reply_text(msg, parse_mode='Markdown')
            
        except Exception as e:
            logger.error(f"Errore comando /players: {e}")
            await update.message.reply_text(f"❌ Errore: {str(e)}")
    
    async def cmd_rules(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /rules - Mostra regole del clan"""
        rules_msg = f"""
📜 *Regole del Clan*

*Attacchi Guerra:*
- Ogni giocatore DEVE completare tutti gli attacchi (2 di solito)
- Deadline: ogni giorno entro le 21:00
- 1+ mazzi disponibili = NON hai attaccato
- 0 mazzi = hai completato ✅

*Promozioni:*
- Completa tutti gli attacchi per {self.config['consecutive_wars_for_promotion']} guerre consecutive
- Verrai automaticamente promosso nel ruolo superiore

*Retrocessioni:*
- Manca tutti gli attacchi per {self.config['consecutive_wars_for_demotion']} guerre consecutive
- Verrai automaticamente retrocesso nel ruolo inferiore

*Divieti:*
- 🚫 Attaccare le NAVI avversarie (solo torri)
- Violazione = richiamo immediato

*Comportamenti Sospetti:*
- Pattern irregolari verranno segnalati per revisione manuale
        """
        await update.message.reply_text(rules_msg, parse_mode='Markdown')
    
    async def cmd_promote(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /promote - Promuovi giocatore"""
        if not context.args:
            await update.message.reply_text("Uso: /promote <player_tag>")
            return
        
        player_tag = context.args[0]
        success, message = self.rules_engine.promote_player(player_tag)
        
        if success:
            await update.message.reply_text(f"✅ {message}")
            # Notifica al giocatore
            await self.notification_manager.send_promotion_notification(player_tag)
        else:
            await update.message.reply_text(f"❌ {message}")
    
    async def cmd_demote(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /demote - Retrocedi giocatore"""
        if not context.args:
            await update.message.reply_text("Uso: /demote <player_tag>")
            return
        
        player_tag = context.args[0]
        success, message = self.rules_engine.demote_player(player_tag)
        
        if success:
            await update.message.reply_text(f"⬇️ {message}")
            # Notifica al giocatore
            await self.notification_manager.send_demotion_notification(player_tag)
        else:
            await update.message.reply_text(f"❌ {message}")
    
    async def cmd_warn(self, update: Update, context: ContextTypes.DEFAULT_TYPE):
        """Comando /warn - Richiama giocatore"""
        if len(context.args) < 2:
            await update.message.reply_text("Uso: /warn <player_tag> <motivo>")
            return
        
        player_tag = context.args[0]
        reason = " ".join(context.args[1:])
        
        success = self.db.add_warning(player_tag, reason)
        
        if success:
            await update.message.reply_text(f"⚠️ Richiamo inviato a {player_tag}: {reason}")
            await self.notification_manager.send_warning_notification(player_tag, reason)
        else:
            await update.message.reply_text("❌ Giocatore non trovato")
    
    async def scheduled_war_check(self):
        """Controllo programmato guerre (ogni giorno alle 21:00)"""
        logger.info("Esecuzione controllo guerra programmato")
        
        try:
            # Recupera guerra corrente
            war_data = await self.clash_api.get_current_war(self.config['clan_tag'])
            
            if not war_data or war_data.get('state') == 'notInWar':
                logger.info("Nessuna guerra in corso")
                return
            
            # Identifica giocatori che non hanno attaccato
            incomplete_players = []
            
            for member in war_data.get('clan', {}).get('members', []):
                tag = member.get('tag')
                name = member.get('name')
                attacks = len(member.get('cards', []))
                
                # 1+ mazzi = non ha completato
                if attacks < 2:  # Assume 2 attacchi max
                    incomplete_players.append({
                        'tag': tag,
                        'name': name,
                        'attacks': attacks
                    })
                    
                    # Aggiorna database
                    self.war_tracker.record_war_participation(
                        tag, 
                        name, 
                        attacks,
                        war_data.get('startTime')
                    )
            
            # Invia notifiche
            if incomplete_players:
                message = "⚠️ *ATTENZIONE - Report Guerra*\n\n"
                message += "I seguenti giocatori NON hanno completato gli attacchi:\n\n"
                
                for player in incomplete_players:
                    message += f"❌ {player['name']} ({player['tag']}): {player['attacks']}/2 attacchi\n"
                
                message += "\n⏰ Completate entro le 21:00 di domani!"
                
                await self.notification_manager.send_message(message, parse_mode='Markdown')
                
                # Controlla regole per retrocessioni
                self.rules_engine.check_demotions(incomplete_players)
            
            # Controlla promozioni
            self.rules_engine.check_promotions()
            
            # Controlla comportamenti sospetti
            suspicious = self.rules_engine.detect_suspicious_behavior(war_data)
            if suspicious:
                await self.notification_manager.send_suspicious_alert(suspicious)
            
            logger.info(f"Controllo completato. {len(incomplete_players)} giocatori incompleti.")
            
        except Exception as e:
            logger.error(f"Errore controllo programmato: {e}")
    
    async def run_scheduled_tasks(self):
        """Esegue task programmati"""
        while True:
            now = datetime.now()
            target_time = now.replace(
                hour=int(self.config['war_check_time'].split(':')[0]),
                minute=int(self.config['war_check_time'].split(':')[1]),
                second=0,
                microsecond=0
            )
            
            if now >= target_time:
                # Se è già passata l'ora, programma per domani
                from datetime import timedelta
                target_time += timedelta(days=1)
            
            seconds_to_wait = (target_time - datetime.now()).total_seconds()
            logger.info(f"Prossimo controllo tra {seconds_to_wait:.0f} secondi")
            
            await asyncio.sleep(seconds_to_wait)
            await self.scheduled_war_check()
    
    async def run(self):
        """Avvia il bot"""
        await self.initialize()
        
        # Avvia bot Telegram
        await self.application.initialize()
        await self.application.start()
        
        logger.info("Bot Telegram avviato")
        
        # Avvia task programmati in background
        scheduler_task = asyncio.create_task(self.run_scheduled_tasks())
        
        # Mantieni il bot in esecuzione
        while True:
            await asyncio.sleep(1)
            
            # Processa aggiornamenti
            if self.application.updater:
                pass  # Gli aggiornamenti sono gestiti automaticamente


async def main():
    """Funzione main"""
    # Crea directory necessarie
    Path("data").mkdir(exist_ok=True)
    Path("logs").mkdir(exist_ok=True)
    
    bot = ClanWarBot()
    
    try:
        await bot.run()
    except KeyboardInterrupt:
        logger.info("Bot arrestato dall'utente")
    except Exception as e:
        logger.error(f"Errore critico: {e}")
        raise


if __name__ == "__main__":
    asyncio.run(main())
