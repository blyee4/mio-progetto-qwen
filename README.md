# Clash Royale Clan War Manager

Sistema automatico per la gestione delle guerre di clan in Clash Royale con integrazione Telegram.

## Funzionalità

- ✅ Monitoraggio automatico attacchi guerra (1+ mazzi = non ha attaccato, 0 mazzi = ha completato)
- ✅ Notifiche Telegram giornaliere alle 21:00 per player che non hanno attaccato
- ✅ Tracciamento storico performance giocatori
- ✅ Sistema automatico promozioni/retrocessioni
- ✅ Rilevamento comportamenti sospetti (attacco navi avversarie)
- ✅ Richiami automatici per violazioni regole
- ✅ Dashboard analytics per decisioni strategiche

## Requisiti

- Python 3.8+
- API Key Clash Royale (https://developer.clashroyale.com/)
- Bot Token Telegram (@BotFather)
- Database SQLite (incluso)

## Installazione

```bash
pip install -r requirements.txt
```

## Configurazione

1. Copia `config.example.yaml` in `config.yaml`
2. Inserisci le tue API key e token
3. Popola il database con i membri del clan

## Utilizzo

```bash
# Avvio bot principale
python main.py

# Script manuale per test
python scripts/check_war_status.py

# Analisi storica
python scripts/analyze_performance.py
```

## Struttura Criteri Automatici

### Retrocessione
- Non completa tutti gli attacchi per 2 guerre consecutive

### Promozione
- Completa tutti gli attacchi per 2 guerre consecutive

### Richiamo
- Attacca navi avversarie (vietato)
- Pattern di attacco sospetti

## API Economiche Opzionali

Il sistema supporta integrazione con:
- DeepSeek API
- Alibaba Cloud API

Per analisi avanzata dei pattern di gioco.
