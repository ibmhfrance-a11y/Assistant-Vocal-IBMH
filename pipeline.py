# pipeline.py — point d'entrée de l'assistant
#
# Mode TEXTE  : python3 pipeline.py
# Mode VOCAL  : python3 pipeline.py --vocal
#
# En mode vocal :
#   • STT : Whisper (openai-whisper) — transcription locale
#   • TTS : Coqui TTS               — synthèse vocale locale
#
# Bascule en cours de session avec la commande /vocal

import argparse
import asyncio
import sys
from pathlib import Path

# Ajoute le dossier courant au path pour les imports
sys.path.insert(0, str(Path(__file__).parent))

from agent import AssistantAgent
from memory import initialiser_demo

# Import des fonctions vocales (optionnel — ne plante pas si absent)
try:
    from voice import ecouter, parler, parler_async, attendre_fin_tts
    VOICE_DISPONIBLE = True
except ImportError:
    VOICE_DISPONIBLE = False


# ══════════════════════════════════════════════════════════════════
# COMMANDES SPÉCIALES (tapées dans le terminal)
# ══════════════════════════════════════════════════════════════════

COMMANDES = {
    "/quitter": "Quitter l'assistant",
    "/reset":   "Effacer l'historique de la conversation",
    "/vocal":   "Basculer entre le mode texte et le mode vocal",
    "/aide":    "Afficher cette aide",
}


def afficher_aide():
    print("\nCommandes disponibles :")
    for cmd, desc in COMMANDES.items():
        print(f"  {cmd:12} — {desc}")
    print()


# ══════════════════════════════════════════════════════════════════
# BOUCLE PRINCIPALE
# ══════════════════════════════════════════════════════════════════

async def boucle_conversation(mode_vocal: bool = False):
    # ── En-tête ─────────────────────────────────────────────────
    print("=" * 55)
    if mode_vocal:
        print("  Assistant Vocal — mode VOCAL 🎤🔊")
    else:
        print("  Assistant Vocal — mode texte")
    print("  (tape /aide pour les commandes, /quitter pour sortir)")
    print("=" * 55)

    if mode_vocal and not VOICE_DISPONIBLE:
        print(
            "⚠️  Modules vocaux introuvables. Lance d'abord :\n"
            "   pip install openai-whisper TTS sounddevice soundfile numpy\n"
            "   Passage en mode texte.\n"
        )
        mode_vocal = False

    # État courant du mode (peut être basculé avec /vocal)
    vocal = mode_vocal

    # Initialise le store avec des données de démo
    initialiser_demo()

    # Crée et initialise l'agent
    agent = AssistantAgent(user_id="utilisateur_principal")

    print("\nConnexion au serveur MCP...")
    try:
        await agent.initialiser()
    except Exception as e:
        print(f"Erreur d'initialisation : {e}")
        print("Vérifie que le fichier servers/tools_server.py existe.")
        return

    print("\nPrêt ! Pose ta question.\n")

    while True:
        # ── Lecture de l'input (texte ou micro) ────────────────
        try:
            if vocal:
                # Mode vocal : capture audio → Whisper → texte
                texte = ecouter().strip()
                if not texte:
                    print("(rien entendu, réessaie)")
                    continue
            else:
                # Mode texte : saisie clavier classique
                texte = input("Toi : ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nAu revoir !")
            break

        if not texte:
            continue

        # ── Commandes spéciales ─────────────────────────────────
        if texte == "/quitter":
            print("Au revoir !")
            break

        if texte == "/reset":
            agent.reinitialiser_historique()
            print("Historique effacé.")
            continue

        if texte == "/vocal":
            if not VOICE_DISPONIBLE:
                print(
                    "⚠️  Modules vocaux manquants. Installe-les avec :\n"
                    "   pip install openai-whisper TTS sounddevice soundfile numpy"
                )
            else:
                vocal = not vocal
                etat = "activé 🎤" if vocal else "désactivé ⌨️"
                print(f"Mode vocal {etat}.")
            continue

        if texte == "/aide":
            afficher_aide()
            continue

        # ── Appel à l'agent ─────────────────────────────────────
        print("Assistant : ", end="", flush=True)
        try:
            phrase_courante = ""
            async for chunk in agent.repondre_stream(texte):
                print(chunk, end="", flush=True)
                
                if vocal:
                    phrase_courante += chunk
                    # Si on détecte une fin de phrase, on l'envoie au TTS
                    if any(p in chunk for p in [".", "!", "?", "\n"]):
                        parler_async(phrase_courante.strip())
                        phrase_courante = ""
            
            if vocal:
                # Envoie le dernier morceau si nécessaire
                if phrase_courante.strip():
                    parler_async(phrase_courante.strip())
                
                # Attend que l'assistant ait fini de parler avant de réécouter
                attendre_fin_tts()

        except Exception as e:
            print(f"\n[Erreur] {e}")
            print("Réessaie ou tape /reset pour repartir.")

        print()

    await agent.fermer()


# ══════════════════════════════════════════════════════════════════
# LANCEMENT
# ══════════════════════════════════════════════════════════════════

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Assistant Vocal")
    parser.add_argument(
        "--vocal",
        action="store_true",
        help="Démarre directement en mode vocal (STT Whisper + TTS Coqui)",
    )
    args = parser.parse_args()

    asyncio.run(boucle_conversation(mode_vocal=args.vocal))
