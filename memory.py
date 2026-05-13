# memory.py — gestion de la mémoire court et long terme

from langgraph.store.memory import InMemoryStore
from config import DEFAULT_USER_ID


# ══════════════════════════════════════════════════════════════════
# STORE — mémoire long-terme (persiste entre les conversations)
# ══════════════════════════════════════════════════════════════════
#
# Organisé en "namespaces" (comme des tiroirs) :
#   ("preferences", user_id)  → préférences utilisateur
#   ("souvenirs", user_id)    → infos importantes mémorisées
#   ("profil", user_id)       → nom, habitudes, contexte perso
#
# En production, remplace InMemoryStore par un store persistant
# (SQLite, Redis, etc.) pour vraiment survivre au redémarrage.

store = InMemoryStore()


def sauvegarder_preference(cle: str, valeur: str, user_id: str = DEFAULT_USER_ID):
    """Sauvegarde une préférence utilisateur dans le store."""
    prefs = store.get(("preferences",), user_id)
    data = prefs.value if prefs else {}
    data[cle] = valeur
    store.put(("preferences",), user_id, data)


def lire_preferences(user_id: str = DEFAULT_USER_ID) -> dict:
    """Lit toutes les préférences de l'utilisateur."""
    prefs = store.get(("preferences",), user_id)
    return prefs.value if prefs else {}


def sauvegarder_souvenir(cle: str, valeur: str, user_id: str = DEFAULT_USER_ID):
    """Sauvegarde une information importante à long terme."""
    souvenirs = store.get(("souvenirs",), user_id)
    data = souvenirs.value if souvenirs else {}
    data[cle] = valeur
    store.put(("souvenirs",), user_id, data)


def lire_souvenirs(user_id: str = DEFAULT_USER_ID) -> dict:
    """Lit tous les souvenirs mémorisés."""
    souvenirs = store.get(("souvenirs",), user_id)
    return souvenirs.value if souvenirs else {}


def construire_contexte_long_terme(user_id: str = DEFAULT_USER_ID) -> str:
    """
    Construit un bloc de texte résumant ce que l'assistant
    sait de l'utilisateur — injecté dans le system prompt.
    """
    prefs = lire_preferences(user_id)
    souvenirs = lire_souvenirs(user_id)

    lignes = []

    if prefs:
        lignes.append("Préférences connues de l'utilisateur :")
        for cle, valeur in prefs.items():
            lignes.append(f"  - {cle} : {valeur}")

    if souvenirs:
        lignes.append("Informations mémorisées :")
        for cle, valeur in souvenirs.items():
            lignes.append(f"  - {cle} : {valeur}")

    return "\n".join(lignes) if lignes else ""


# ══════════════════════════════════════════════════════════════════
# Données de démonstration (optionnel — retire si tu veux partir de zéro)
# ══════════════════════════════════════════════════════════════════

def initialiser_demo():
    """Pré-remplit le store avec quelques exemples pour tester."""
    sauvegarder_preference("style_reponse", "concis et naturel pour la voix")
    sauvegarder_preference("langue", "français")
    sauvegarder_souvenir("projet_principal", "assistant vocal avec Ollama et MCP")
    print("Store initialisé avec des données de démo.")
