#!/usr/bin/env python3
"""
Script per aggiungere giocatori al database
Uso: python scripts/add_players.py
"""

import sys
import os

# Aggiungi la root del progetto al path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.database import DatabaseManager


def main():
    """Aggiunge giocatori interattivamente"""
    
    # Inizializza database
    db = DatabaseManager("data/clan_war_manager.db")
    
    print("=" * 50)
    print("🏆 CLASH ROYALE CLAN WAR MANAGER")
    print("=" * 50)
    print("\n📝 AGGIUNTA GIOCATORI AL DATABASE\n")
    
    players_added = []
    
    while True:
        print("-" * 40)
        tag = input("Player Tag (es. #ABC1234): ").strip()
        if not tag:
            break
        
        if not tag.startswith('#'):
            tag = '#' + tag
        
        name = input("Player Name: ").strip()
        if not name:
            print("❌ Nome richiesto!\n")
            continue
        
        telegram_username = input("Telegram Username (opzionale, senza @): ").strip()
        if telegram_username and not telegram_username.startswith('@'):
            telegram_username = '@' + telegram_username
        
        role = input("Ruolo [Member/Elder/Co-Leader/Leader] (default: Member): ").strip()
        if not role:
            role = 'Member'
        
        # Aggiungi al database
        success = db.add_member(tag, name, telegram_username if telegram_username else None, role)
        
        if success:
            print(f"✅ Giocatore aggiunto: {name} ({tag})")
            players_added.append({'tag': tag, 'name': name})
        else:
            print(f"❌ Errore nell'aggiunta di {name}")
        
        cont = input("\nAggiungere un altro giocatore? [y/N]: ").strip().lower()
        if cont != 'y':
            break
    
    print("\n" + "=" * 50)
    print(f"✅ {len(players_added)} giocatori aggiunti con successo!")
    print("=" * 50)
    
    if players_added:
        print("\n📋 Riepilogo:")
        for p in players_added:
            print(f"  • {p['name']} ({p['tag']})")


if __name__ == "__main__":
    main()
