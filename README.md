# 🎙️ Assistant Vocal

Un assistant IA vocal local, construit avec Python. Il tourne entièrement **en local** — aucune API cloud requise.

---

## ✨ Fonctionnalités

- 💬 **Mode texte** — interaction clavier classique
- 🎤 **Mode vocal** — parle, l'assistant t'écoute et te répond à voix haute
- 🧠 **Mémoire** — préférences et souvenirs persistants entre les échanges
- 🛠️ **Outils MCP** — lecture/écriture de fichiers, exécution de commandes, notes, calculs
- 🔄 **Bascule à chaud** — passe du mode texte au mode vocal avec `/vocal`

---

## 🏗️ Architecture

```
pipeline.py          ←  Point d'entrée (texte ou vocal)
    │
    ├── voice.py      ←  STT : Whisper  |  TTS : Coqui
    ├── agent.py      ←  Logique LLM (Ollama)
    ├── memory.py     ←  Mémoire court/long terme
    ├── config.py     ←  Configuration centrale
    └── servers/
        └── tools_server.py  ←  Serveur MCP (fichiers, système, notes, calcul)
```

---

## ⚡ Installation

### 1. Prérequis

- Python 3.10+
- [Ollama](https://ollama.ai) installé et un modèle téléchargé :
  ```bash
  ollama pull llama3.1
  ```

### 2. Dépendances Python

```bash
# Dépendances de base
pip install fastmcp langgraph

# Dépendances vocales (facultatif — uniquement pour le mode vocal)
pip install openai-whisper TTS sounddevice soundfile numpy
```

---

## 🚀 Lancement

### Mode texte (développement, sans micro)
```bash
python pipeline.py
```

### Mode vocal (micro + haut-parleur)
```bash
python pipeline.py --vocal
```

---

## 🕹️ Commandes disponibles en session

| Commande   | Description                                   |
|------------|-----------------------------------------------|
| `/aide`    | Affiche la liste des commandes                |
| `/reset`   | Efface l'historique de la conversation        |
| `/vocal`   | Bascule entre le mode texte et le mode vocal  |
| `/quitter` | Quitte l'assistant                            |

---

## 🛠️ Outils MCP disponibles

| Catégorie    | Outils                                              |
|--------------|-----------------------------------------------------|
| 📁 Fichiers  | `lire_fichier`, `ecrire_fichier`, `lister_dossier`  |
| 💻 Système   | `date_heure_actuelle`, `executer_commande`          |
| 📝 Notes     | `ajouter_note`, `lire_notes`                        |
| 🔢 Calcul    | `calculer`                                          |

---

## ⚙️ Configuration

Tout se passe dans `config.py` :

```python
OLLAMA_MODEL   = "llama3.1"               # Modèle LLM
OLLAMA_BASE_URL = "http://localhost:11434" # URL Ollama
```

Et dans `voice.py` pour les modèles vocaux :

```python
WHISPER_MODEL  = "base"                          # tiny | base | small | medium | large
COQUI_MODEL    = "tts_models/fr/mai/tacotron2-DDC"  # tts --list_models pour voir les options
```

---

## 🧩 Étendre le projet

- **Ajouter un outil** → ajouter une fonction `@mcp.tool()` dans `tools_server.py`
- **Changer la voix** → modifier `COQUI_MODEL` dans `voice.py`
- **Changer le modèle STT** → modifier `WHISPER_MODEL` dans `voice.py`
- **Changer le LLM** → modifier `OLLAMA_MODEL` dans `config.py`
- **Persistance** → remplacer `InMemoryStore` par SQLite/Redis dans `memory.py`

---

## 📦 Dépendances principales

| Bibliothèque      | Rôle                              |
|-------------------|-----------------------------------|
| `fastmcp`         | Serveur MCP & orchestration outils|
| `langgraph`       | Mémoire & graphe de conversation  |
| `ollama`          | Inférence LLM locale              |
| `openai-whisper`  | Transcription vocale (STT)        |
| `TTS` (Coqui)     | Synthèse vocale (TTS)             |
| `sounddevice`     | Capture & lecture audio           |

---

## 📄 License

Prototype personnel — libre d'utilisation et de modification.
