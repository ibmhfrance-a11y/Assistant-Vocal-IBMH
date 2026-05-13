# config.py — configuration centrale de l'assistant

from dataclasses import dataclass, field

# ─── Modèle Ollama ────────────────────────────────────────────────
OLLAMA_MODEL = "llama3.1:8b"          # change ici si tu utilises un autre modèle
OLLAMA_BASE_URL = "http://localhost:11434"

# ─── Mémoire ─────────────────────────────────────────────────────
# Déclenche la résumé automatique au-delà de ce nombre de tokens
SUMMARIZATION_TOKEN_TRIGGER = 4000
# Nombre de messages récents à conserver après résumé
SUMMARIZATION_KEEP_MESSAGES = 10

# ─── Identifiant utilisateur ──────────────────────────────────────
# Pour la mémoire long-terme (store)
DEFAULT_USER_ID = "utilisateur_principal"

# ─── Serveur MCP ─────────────────────────────────────────────────
MCP_SERVER_SCRIPT = "servers/tools_server.py"

# ─── Contexte runtime ────────────────────────────────────────────
@dataclass
class AssistantContext:
    """
    Runtime context : informations statiques passées à chaque invocation.
    Accessibles dans les outils via runtime.context
    """
    user_id: str = DEFAULT_USER_ID
    # Ajoute ici d'autres infos statiques : api_key, langue, fuseau horaire...
    langue: str = "fr"
    nom_utilisateur: str = "ami"
