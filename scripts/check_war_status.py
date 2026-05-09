#!/usr/bin/env python3
"""
Script per testare il controllo guerra
Uso: python scripts/check_war_status.py
"""

import sys
import os
import asyncio

# Aggiungi la root del progetto al path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import yaml
from modules.database import DatabaseManager
from modules.clash_api import ClashRoyaleAPI
from modules.war_tracker import WarTracker


async def main():
    """Testa il controllo dello stato della guerra"""
    
    # Carica configurazione
    config_path = "config/config.yaml"
    
    if not os.path.exists(config_path):
        print("❌ File di configurazione non trovato!")
        print(f"Crea {config_path} copiando da config/config.example.yaml")
        return
    
    with open(config_path, 'r', encoding='utf-8') as f:
        config = yaml.safe_load(f)
    
    print("=" * 60)
    print("🏆 CLASH ROYALE WAR STATUS CHECK")
    print("=" * 60)
    
    # Inizializza componenti
    db = DatabaseManager(config['database_path'])
    api = ClashRoyaleAPI(config['clash_royale_api_key'])
    war_tracker = WarTracker(db)
    
    clan_tag = config['clan_tag']
    print(f"\n🔍 Controllo clan: {clan_tag}\n")
    
    try:
        # Recupera guerra corrente
        print("⚔️  Recupero guerra in corso...")
        war_data = await api.get_current_war(clan_tag)
        
        if not war_data:
            print("❌ Nessuna guerra in corso o errore API")
            return
        
        state = war_data.get('state', 'unknown')
        print(f"Stato guerra: {state.upper()}")
        
        if state == 'notInWar':
            print("\n✅ Il clan non è in guerra al momento")
            return
        
        # Analisi attacchi
        print("\n" + "-" * 60)
        print("📊 ANALISI ATTACCHI")
        print("-" * 60)
        
        clan = war_data.get('clan', {})
        members = clan.get('members', [])
        
        completed = []
        incomplete = []
        ship_violators = []
        
        for member in members:
            tag = member.get('tag', '#Unknown')
            name = member.get('name', 'Unknown')
            cards = member.get('cards', [])
            num_attacks = len(cards)
            
            # Controlla attacco nave
            ships_attacked = False
            for card in cards:
                attack_kind = card.get('attackKind', '')
                if 'ship' in attack_kind.lower():
                    ships_attacked = True
                    break
            
            player_info = {
                'tag': tag,
                'name': name,
                'attacks': num_attacks,
                'ships': ships_attacked
            }
            
            if num_attacks >= 2:
                completed.append(player_info)
            else:
                incomplete.append(player_info)
            
            if ships_attacked:
                ship_violators.append(player_info)
        
        print(f"\n✅ COMPLETI ({len(completed)}):")
        for p in completed:
            ship_note = " ⚠️ NAVI!" if p['ships'] else ""
            print(f"   • {p['name']} ({p['tag']}): {p['attacks']} attacchi{ship_note}")
        
        print(f"\n⏳ INCOMPLETI ({len(incomplete)}):")
        for p in incomplete:
            print(f"   • {p['name']} ({p['tag']}): {p['attacks']}/2 attacchi")
        
        if ship_violators:
            print(f"\n🚨 VIOLAZIONI NAVI ({len(ship_violators)}):")
            for p in ship_violators:
                print(f"   • {p['name']} ({p['tag']}) - Ha attaccato la nave!")
        
        # Statistiche
        print("\n" + "-" * 60)
        print("📈 STATISTICHE")
        print("-" * 60)
        
        total = len(members)
        completion_rate = (len(completed) / total * 100) if total > 0 else 0
        
        print(f"Totale giocatori: {total}")
        print(f"Completati: {len(completed)}")
        print(f"Incompleti: {len(incomplete)}")
        print(f"Tasso completamento: {completion_rate:.1f}%")
        print(f"Violazioni navi: {len(ship_violators)}")
        
        # Salva nel database
        print("\n💾 Salvataggio dati nel database...")
        for member in members:
            tag = member.get('tag')
            name = member.get('name')
            attacks = len(member.get('cards', []))
            
            war_tracker.record_war_participation(
                player_tag=tag,
                player_name=name,
                attacks_made=attacks,
                war_start_time=war_data.get('startTime')
            )
        
        print("✅ Dati salvati con successo!")
        
        # Report finale
        print("\n" + "=" * 60)
        if incomplete:
            print("⚠️  REPORT: Ci sono giocatori che devono ancora attaccare!")
            print("=" * 60)
            print("\nMessaggio consigliato per Telegram:")
            print("-" * 60)
            print("⚠️ *ATTENZIONE - Report Guerra*\\n")
            print("I seguenti giocatori NON hanno completato gli attacchi:\\n")
            for p in incomplete:
                print(f"❌ {p['name']} ({p['tag']}): {p['attacks']}/2 attacchi")
            print("\\n⏰ Completate entro le 21:00 di domani!")
        else:
            print("✅ OTTIMO! Tutti i giocatori hanno completato gli attacchi!")
        
        print("=" * 60)
        
    except Exception as e:
        print(f"\n❌ Errore: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    asyncio.run(main())
