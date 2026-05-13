# GEMINI.md – Project Overview

## Introduction
This repository implements **Assistant Vocal**, a voice‑enabled AI assistant built with Python. It supports two modes:
- **Mode texte** : interaction clavier classique (`pipeline.py`)
- **Mode vocal** : microphone → Whisper (STT) → LLM → Coqui TTS → haut‑parleur (`pipeline.py --vocal`)

A **MCP (Model Context Protocol) server** (`tools_server.py`) expose des outils (fichiers, système, notes, calculs) que l'agent peut invoquer.

## Directory Structure
```
Assistant Vocal/
│   config.py          # Configuration centrale et contexte runtime
│   memory.py          # Mémoire court/long terme (InMemoryStore langgraph)
│   pipeline.py        # Point d'entrée — mode texte et mode vocal
│   voice.py           # STT (Whisper) + TTS (Coqui) — fonctions ecouter() et parler()
│   agent.py           # Cœur de l'AssistantAgent (non montré)
│   servers/
│   └── tools_server.py  # Serveur MCP FastMCP
```

## Key Files

### `config.py`
* Constantes : modèle Ollama, seuils de résumé, identifiant utilisateur par défaut.
* Dataclass **`AssistantContext`** portant les informations runtime (user_id, langue, nom_utilisateur).

### `memory.py`
* `InMemoryStore` organisé en namespaces : `preferences`, `souvenirs`, `profil`.
* Fonctions : `sauvegarder_preference`, `lire_preferences`, `sauvegarder_souvenir`, `lire_souvenirs`, `construire_contexte_long_terme`.
* `initialiser_demo()` pré‑remplit des données de test au démarrage.
* ⚠️ **En production** : remplacer `InMemoryStore` par SQLite ou Redis.

### `pipeline.py`
* Point d'entrée principal de l'assistant.
* Supporte deux modes via le flag `--vocal` :
  * **Mode texte** (défaut) : saisie clavier → agent → `print()`
  * **Mode vocal** : `ecouter()` (Whisper) → agent → `parler()` (Coqui TTS)
* Commandes spéciales dans la session :

| Commande  | Description                                 |
|-----------|---------------------------------------------|
| `/aide`   | Affiche les commandes disponibles           |
| `/reset`  | Efface l'historique de la conversation      |
| `/vocal`  | Bascule entre le mode texte et vocal à chaud|
| `/quitter`| Quitte l'assistant                          |

### `voice.py`
* **`ecouter() -> str`** — Enregistre le micro (sounddevice), sauvegarde en WAV temporaire, transcrit avec **OpenAI Whisper** (modèle `base`, local, aucune API requise).
* **`parler(texte: str)`** — Synthétise le texte avec **Coqui TTS** (`tts_models/fr/mai/tacotron2-DDC`) et lit l'audio via sounddevice.
* Configuration dans le fichier : `WHISPER_MODEL`, `WHISPER_LANGUAGE`, `COQUI_MODEL`, `ENREGISTREMENT_MAX_SECONDES`.
* Import optionnel — si les dépendances sont absentes, la pipeline reste fonctionnelle en mode texte.

### `tools_server.py`
* Serveur **FastMCP** nommé *AssistantVocal*, transport `stdio`.
* Outils exposés :

| Catégorie     | Fonctions                                              |
|---------------|--------------------------------------------------------|
| Fichiers      | `lire_fichier`, `ecrire_fichier`, `lister_dossier`     |
| Système       | `date_heure_actuelle`, `executer_commande` (whitelist) |
| Notes         | `ajouter_note`, `lire_notes`                           |
| Calculatrice  | `calculer`                                             |

## Running the Assistant

### Mode texte (développement)
```bash
python pipeline.py
```

### Mode vocal (micro + haut-parleur)
```bash
python pipeline.py --vocal
```

### Serveur MCP uniquement
```bash
python servers/tools_server.py
```

## Installation des dépendances vocales
```bash
pip install openai-whisper TTS sounddevice soundfile numpy
```

## Extending / Customising
* **Modèle LLM** — Modifier `OLLAMA_MODEL` et `OLLAMA_BASE_URL` dans `config.py`.
* **Modèle STT** — Changer `WHISPER_MODEL` dans `voice.py` (`tiny`, `base`, `small`, `medium`, `large`).
* **Modèle TTS** — Changer `COQUI_MODEL` dans `voice.py` (`tts --list_models` pour voir les options).
* **Nouveaux outils** — Ajouter des fonctions `@mcp.tool()` dans `tools_server.py`.
* **Persistance** — Remplacer `InMemoryStore` par un store SQLite/Redis dans `memory.py`.

## License & Credits
Prototype personnel. Utilise :
- [FastMCP](https://github.com/jlowin/fastmcp) pour l'orchestration des outils
- [Ollama](https://ollama.ai) pour l'inférence LLM locale
- [OpenAI Whisper](https://github.com/openai/whisper) pour la transcription vocale
- [Coqui TTS](https://github.com/coqui-ai/TTS) pour la synthèse vocale

---
*Mis à jour par l'assistant Antigravity.*
