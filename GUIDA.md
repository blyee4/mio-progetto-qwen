# Guida all'Installazione e Utilizzo

## 🏆 Clash Royale Clan War Manager

Sistema automatico per la gestione delle guerre di clan in Clash Royale con integrazione Telegram.

---

## 📋 Prerequisiti

1. **Python 3.8+** installato
2. **API Key Clash Royale** - Ottienila da https://developer.clashroyale.com/
3. **Bot Telegram** - Crea un bot tramite @BotFather su Telegram
4. **Chat ID Telegram** - Il gruppo/canale dove inviare le notifiche

---

## 🚀 Installazione

### 1. Clona o scarica il progetto

```bash
cd /workspace
```

### 2. Installa le dipendenze

```bash
pip install -r requirements.txt
```

### 3. Configura il progetto

```bash
# Copia il file di configurazione di esempio
cp config/config.example.yaml config/config.yaml
```

### 4. Modifica `config/config.yaml`

Apri il file e inserisci i tuoi dati:

```yaml
# Clash Royale API
clash_royale_api_key: "LA_TUA_API_KEY_QUI"

# Telegram Bot
telegram_bot_token: "IL_TUO_BOT_TOKEN_QUI"
telegram_chat_id: "LA_CHAT_ID_DEL_GRUPPO_QUI"

# Clan Settings
clan_tag: "#ILTUOCLAN"  # Esempio: #2ABC1234

# War Settings
war_check_time: "21:00"  # Ora controllo quotidiano
timezone: "Europe/Rome"

# Rules Configuration
consecutive_wars_for_promotion: 2
consecutive_wars_for_demotion: 2
attack_ships_allowed: false
```

---

## 🔧 Come Ottenere le Chiavi

### API Key Clash Royale

1. Vai su https://developer.clashroyale.com/
2. Accedi con il tuo account Supercell
3. Clicca su "Get Started" o "My Apps"
4. Crea una nuova API Key
5. Inserisci un nome (es. "Clan War Bot") e l'URL callback (puoi mettere localhost)
6. Copia la chiave generata

### Bot Telegram

1. Apri Telegram e cerca @BotFather
2. Invia `/newbot`
3. Scegli un nome per il bot (es. "Clan War Manager")
4. Scegli un username per il bot (deve finire con "bot", es. "myclanwarbot")
5. Copia il token che ti viene fornito

### Chat ID Telegram

1. Aggiungi il tuo bot al gruppo/canale del clan
2. Rendilo amministratore (consigliato per inviare messaggi)
3. Invia un messaggio nel gruppo
4. Usa questo bot per ottenere la chat ID: @getidsbot
5. Oppure visita: https://api.telegram.org/bot<TUO_TOKEN>/getUpdates

---

## 📝 Configurazione Iniziale

### Aggiungere i giocatori al database

```bash
python scripts/add_players.py
```

Segui le istruzioni per inserire:
- Player Tag (es. #ABC1234)
- Nome giocatore
- Username Telegram (opzionale)
- Ruolo nel clan

### Verificare la connessione alle API

```bash
python scripts/check_war_status.py
```

Questo script:
- Controlla se c'è una guerra in corso
- Mostra chi ha completato gli attacchi
- Identifica violazioni (attacco navi)
- Salva i dati nel database

---

## 🤖 Avvio del Bot

### Modalità normale

```bash
python main.py
```

Il bot rimarrà in esecuzione e:
- Risponderà ai comandi Telegram
- Controllerà automaticamente le guerre ogni giorno alle 21:00
- Invierà notifiche per giocatori incompleti

### Modalità background (Linux/Mac)

```bash
nohup python main.py > bot.log 2>&1 &
```

### Con systemd (produzione)

Crea `/etc/systemd/system/clan-war-bot.service`:

```ini
[Unit]
Description=Clash Royale Clan War Bot
After=network.target

[Service]
Type=simple
User=tuo_utente
WorkingDirectory=/workspace
ExecStart=/usr/bin/python3 /workspace/main.py
Restart=always

[Install]
WantedBy=multi-user.target
```

Poi avvia:

```bash
sudo systemctl enable clan-war-bot
sudo systemctl start clan-war-bot
sudo systemctl status clan-war-bot
```

---

## 💬 Comandi Telegram Disponibili

| Comando | Descrizione |
|---------|-------------|
| `/start` | Messaggio di benvenuto e lista comandi |
| `/status` | Stato attuale della guerra |
| `/war` | Dettagli guerra in corso con performance membri |
| `/players` | Lista tutti i membri con statistiche |
| `/rules` | Mostra le regole del clan |
| `/promote <tag>` | Promuovi manualmente un giocatore |
| `/demote <tag>` | Retrocedi manualmente un giocatore |
| `/warn <tag> <motivo>` | Invia richiamo a un giocatore |

---

## 📊 Script di Analisi

### Analizzare le performance

```bash
python scripts/analyze_performance.py
```

Mostra:
- Top player per completion rate
- Giocatori da migliorare
- Giocatori promuovibili
- Giocatori a rischio retrocessione
- Richiami attivi

### Controllo rapido guerra

```bash
python scripts/check_war_status.py
```

Verifica istantanea dello stato guerra.

---

## ⚙️ Regole Automatiche

### Promozione Automatica
- **Condizione**: Completa tutti gli attacchi per **2 guerre consecutive**
- **Azione**: Promozione al ruolo superiore (Member → Elder → Co-Leader)

### Retrocessione Automatica
- **Condizione**: Non completa gli attacchi per **2 guerre consecutive**
- **Azione**: Retrocessione al ruolo inferiore

### Richiamo Automatico
- **Condizione**: Attacca la nave avversaria (se vietato)
- **Azione**: Richiamo registrato + notifica

### Pattern Sospetti Rilevati
- Attacchi simultanei (stesso secondo)
- Timing ripetitivo (possibile bot)
- Comportamenti coordinati tra membri

---

## 🔍 Integrazione AI (Opzionale)

Il sistema supporta analisi avanzata con:

### DeepSeek API
```yaml
deepseek_api_key: "tua_key_deepseek"
use_ai_analysis: true
```

### Alibaba Cloud (Qwen)
```yaml
alibaba_api_key: "tua_key_alibaba"
use_ai_analysis: true
```

L'AI analizza:
- Pattern comportamentali complessi
- Trend di miglioramento/peggioramento
- Anomalie sottili
- Raccomandazioni personalizzate

---

## 📁 Struttura File

```
/workspace
├── main.py                 # Bot principale
├── requirements.txt        # Dipendenze Python
├── README.md              # Questa guida
├── config/
│   └── config.yaml        # Configurazione (creare da example)
│   └── config.example.yaml
├── data/
│   └── clan_war_manager.db  # Database SQLite (auto-generato)
├── modules/
│   ├── __init__.py
│   ├── database.py        # Gestione database
│   ├── clash_api.py       # API Clash Royale
│   ├── war_tracker.py     # Tracciamento guerre
│   ├── rules_engine.py    # Regole promozioni/retrocessioni
│   ├── notifications.py   # Notifiche Telegram
│   └── ai_analyzer.py     # Analisi AI opzionale
└── scripts/
    ├── __init__.py
    ├── add_players.py     # Aggiungi giocatori
    ├── check_war_status.py  # Controllo guerra
    └── analyze_performance.py  # Analisi performance
```

---

## ❗ Risoluzione Problemi

### "API Key non valida"
- Verifica di aver copiato correttamente la key
- Controlla che non ci siano spazi extra
- Assicurati che l'API key sia attiva sul dashboard

### "Bot non risponde su Telegram"
- Verifica che il token sia corretto
- Controlla che il bot sia aggiunto al gruppo
- Assicurati che abbia permessi di amministratore

### "Nessuna guerra trovata"
- Il clan potrebbe non essere in guerra in questo momento
- Verifica che il clan tag sia corretto (includere #)

### Errori di database
- Elimina `data/clan_war_manager.db` e riavvia il bot
- Verrà ricreato automaticamente

---

## 📞 Supporto

Per problemi o suggerimenti, modifica i file nella cartella `/workspace`.

---

## 🎯 Best Practices

1. **Backup regolare**: Copia periodicamente `data/clan_war_manager.db`
2. **Monitora i log**: Controlla `data/bot.log` per errori
3. **Aggiorna i giocatori**: Quando entra/esce qualcuno dal clan
4. **Revisiona le promozioni**: Anche se automatiche, verifica sempre
5. **Comunica le regole**: Assicurati che tutti conoscano le regole del clan

---

Buon divertimento con la gestione del tuo clan! 🏆🎮
