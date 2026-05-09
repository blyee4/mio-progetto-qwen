#!/usr/bin/env python3
"""
Script per analizzare le performance dei giocatori
Uso: python scripts/analyze_performance.py
"""

import sys
import os

# Aggiungi la root del progetto al path
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from modules.database import DatabaseManager


def main():
    """Analizza le performance dei giocatori"""
    
    print("=" * 60)
    print("🏆 CLASH ROYALE - ANALISI PERFORMANCE")
    print("=" * 60)
    
    # Inizializza database
    db = DatabaseManager("data/clan_war_manager.db")
    
    players = db.get_all_players()
    
    if not players:
        print("\n❌ Nessun giocatore nel database!")
        print("Usa 'python scripts/add_players.py' per aggiungere giocatori")
        return
    
    print(f"\n📊 Analisi di {len(players)} giocatori\n")
    
    # Analizza ogni giocatore
    analysis_results = []
    
    for player in players:
        tag = player['player_tag']
        name = player['player_name']
        role = player['role']
        
        stats = db.get_player_war_stats(tag)
        warnings = db.get_warnings(tag)
        
        result = {
            'name': name,
            'tag': tag,
            'role': role,
            'wars_played': stats.get('wars_played', 0),
            'wars_completed': stats.get('wars_completed', 0),
            'consecutive_completed': stats.get('consecutive_completed', 0),
            'consecutive_incomplete': stats.get('consecutive_incomplete', 0),
            'warnings_count': len(warnings),
            'completion_rate': (stats.get('wars_completed', 0) / stats.get('wars_played', 1) * 100) if stats.get('wars_played', 0) > 0 else 0
        }
        
        analysis_results.append(result)
    
    # Ordina per completion rate
    analysis_results.sort(key=lambda x: x['completion_rate'], reverse=True)
    
    # TOP PLAYER
    print("-" * 60)
    print("🏆 TOP PLAYER (per completion rate)")
    print("-" * 60)
    
    for i, player in enumerate(analysis_results[:5], 1):
        if player['wars_played'] > 0:
            print(f"{i}. {player['name']} ({player['tag']})")
            print(f"   Ruolo: {player['role']}")
            print(f"   Completion: {player['completion_rate']:.1f}%")
            print(f"   Serie positiva: {player['consecutive_completed']} guerre")
            print()
    
    # DA MIGLIORARE
    print("-" * 60)
    print("⚠️  DA MIGLIORARE (completion rate < 50%)")
    print("-" * 60)
    
    needs_improvement = [p for p in analysis_results if p['completion_rate'] < 50 and p['wars_played'] > 0]
    
    if needs_improvement:
        for player in needs_improvement:
            print(f"• {player['name']} ({player['tag']})")
            print(f"   Completion: {player['completion_rate']:.1f}%")
            print(f"   Serie negativa: {player['consecutive_incomplete']} guerre")
            if player['warnings_count'] > 0:
                print(f"   Richiami: {player['warnings_count']}")
            print()
    else:
        print("✅ Tutti i giocatori hanno completion rate >= 50%")
    
    # PROMOVIBILI
    print("-" * 60)
    print("📈 PROMOVIBILI (serie positiva >= 2)")
    print("-" * 60)
    
    promotable = [p for p in analysis_results if p['consecutive_completed'] >= 2]
    
    if promotable:
        for player in promotable:
            print(f"✅ {player['name']} ({player['tag']})")
            print(f"   Serie positiva: {player['consecutive_completed']} guerre consecutive")
            print(f"   Ruolo attuale: {player['role']}")
            print()
    else:
        print("Nessun giocatore attualmente promuovibile")
    
    # RISCHIO RECESSIONE
    print("-" * 60)
    print("🚨 RISCHIO RECESSIONE (serie negativa >= 2)")
    print("-" * 60)
    
    risk_demotion = [p for p in analysis_results if p['consecutive_incomplete'] >= 2]
    
    if risk_demotion:
        for player in risk_demotion:
            print(f"⚠️  {player['name']} ({player['tag']})")
            print(f"   Serie negativa: {player['consecutive_incomplete']} guerre consecutive")
            print(f"   Ruolo attuale: {player['role']}")
            if player['warnings_count'] > 0:
                print(f"   Richiami: {player['warnings_count']}")
            print()
    else:
        print("Nessun giocatore a rischio retrocessione")
    
    # CON RICHIAMI
    print("-" * 60)
    print("⚠️  GIOCATORI CON RICHIAMI")
    print("-" * 60)
    
    has_warnings = [p for p in analysis_results if p['warnings_count'] > 0]
    
    if has_warnings:
        for player in has_warnings:
            print(f"• {player['name']} ({player['tag']})")
            print(f"   Richiami totali: {player['warnings_count']}")
            
            # Recupera dettagli richiami
            warnings = db.get_warnings(player['tag'])
            for w in warnings[:3]:  # Mostra ultimi 3
                print(f"   - {w['reason']} ({w['timestamp'][:10]})")
            print()
    else:
        print("✅ Nessun richiamo registrato")
    
    # RIEPILOGO
    print("=" * 60)
    print("📊 RIEPILOGO GENERALE")
    print("=" * 60)
    
    total_players = len(analysis_results)
    total_wars = sum(p['wars_played'] for p in analysis_results)
    total_completed = sum(p['wars_completed'] for p in analysis_results)
    overall_rate = (total_completed / total_wars * 100) if total_wars > 0 else 0
    
    print(f"Giocatori totali: {total_players}")
    print(f"Guerre totali giocate: {total_wars}")
    print(f"Guerre completate: {total_completed}")
    print(f"Completion rate complessivo: {overall_rate:.1f}%")
    print(f"Giocatori promuovibili: {len(promotable)}")
    print(f"Giocatori a rischio retrocessione: {len(risk_demotion)}")
    print(f"Giocatori con richiami: {len(has_warnings)}")
    
    print("\n" + "=" * 60)
    print("💡 CONSIGLI:")
    print("=" * 60)
    
    if promotable:
        print(f"• Promuovi {len(promotable)} giocatori meritevoli")
    if risk_demotion:
        print(f"• Valuta retrocessione per {len(risk_demotion)} giocatori incostanti")
    if has_warnings:
        print(f"• Revisiona situazioni di {len(has_warnings)} giocatori con richiami")
    if not promotable and not risk_demotion and not has_warnings:
        print("• Situazione ottimale! Continua così! 🎉")
    
    print("=" * 60)


if __name__ == "__main__":
    main()
