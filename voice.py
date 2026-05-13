# voice.py — Fonctions STT et TTS pour le mode vocal
#
# STT : OpenAI Whisper (open-source, tourne localement)
#       pip install openai-whisper sounddevice soundfile numpy
#
# TTS : Coqui TTS (open-source, tourne localement)
#       pip install TTS
#
# Utilisation dans pipeline.py :
#   from voice import ecouter, parler

import io
import tempfile
from pathlib import Path
import ssl
import os
import sys

# ─── Ajout du dossier bin du venv au PATH ──────────────────────────
# Permet à Whisper de trouver le binaire 'ffmpeg' installé dans le venv
venv_bin = str(Path(sys.executable).parent)
if venv_bin not in os.environ["PATH"]:
    os.environ["PATH"] = venv_bin + os.pathsep + os.environ["PATH"]
# ──────────────────────────────────────────────────────────────────

# Fix SSL issue on macOS for model downloading
ssl._create_default_https_context = ssl._create_unverified_context


# ══════════════════════════════════════════════════════════════════
# CONFIGURATION VOIX
# ══════════════════════════════════════════════════════════════════

# Modèle Whisper à utiliser : "tiny", "base", "small", "medium", "large"
# "base" est un bon compromis vitesse / précision pour le français
WHISPER_MODEL = "base"

# Langue cible pour Whisper (None = détection automatique)
WHISPER_LANGUAGE = "fr"

# Modèle Coqui TTS (voix française open-source)
# Liste complète : tts --list_models
COQUI_MODEL = "tts_models/fr/mai/tacotron2-DDC"

# Durée max d'enregistrement en secondes
ENREGISTREMENT_MAX_SECONDES = 10

# Fréquence d'échantillonnage audio
SAMPLE_RATE = 16_000


# ══════════════════════════════════════════════════════════════════
# STT — TRANSCRIPTION AUDIO → TEXTE  (Whisper)
# ══════════════════════════════════════════════════════════════════

def ecouter() -> str:
    """
    Enregistre la voix de l'utilisateur via le microphone et la transcrit
    en texte avec Whisper (modèle open-source qui tourne localement).

    Returns:
        str: Le texte transcrit, ou une chaîne vide si rien n'est détecté.

    Raises:
        ImportError: Si whisper, sounddevice ou soundfile ne sont pas installés.
        RuntimeError: En cas d'erreur d'enregistrement ou de transcription.

    Exemple:
        texte = ecouter()
        print(f"Tu as dit : {texte}")
    """
    try:
        import numpy as np
        import sounddevice as sd
        import soundfile as sf
        import whisper
    except ImportError as e:
        raise ImportError(
            "Modules manquants pour le STT. Installe-les avec :\n"
            "  pip install openai-whisper sounddevice soundfile numpy"
        ) from e

    print("🎤 Écoute... (parle maintenant)")

    # Enregistrement audio intelligent (VAD par seuil d'énergie)
    try:
        import queue
        import time
        import sys
        
        q = queue.Queue()
        def callback(indata, frames, time_info, status):
            if status:
                print(status, file=sys.stderr)
            q.put(indata.copy())

        # Vérification du microphone
        try:
            sd.check_input_settings(samplerate=SAMPLE_RATE, channels=1, dtype="float32")
        except Exception:
            # Tente de trouver un périphérique d'entrée valide si le défaut échoue
            devices = sd.query_devices()
            found_input = False
            for i, dev in enumerate(devices):
                if dev['max_input_channels'] > 0:
                    sd.default.device = (i, sd.default.device[1])
                    found_input = True
                    break
            if not found_input:
                raise RuntimeError("Aucun microphone détecté ou accessible. Vérifie les branchements et les permissions du terminal.")

        SILENCE_THRESHOLD = 0.01  # Seuil de volume (RMS)
        SILENCE_DURATION = 1.2    # Secondes de silence pour considérer la fin de phrase
        
        audio_data = []
        is_speaking = False
        silence_start = None
        start_time = time.time()

        with sd.InputStream(samplerate=SAMPLE_RATE, channels=1, dtype="float32", callback=callback):
            while True:
                if time.time() - start_time > ENREGISTREMENT_MAX_SECONDES:
                    break # Sécurité : coupe à la durée max
                
                try:
                    chunk = q.get(timeout=0.1)
                except queue.Empty:
                    continue
                    
                audio_data.append(chunk)
                rms = np.sqrt(np.mean(chunk**2))
                
                if rms > SILENCE_THRESHOLD:
                    is_speaking = True
                    silence_start = None
                else:
                    if is_speaking:
                        if silence_start is None:
                            silence_start = time.time()
                        elif time.time() - silence_start > SILENCE_DURATION:
                            break # Silence prolongé = fin de la phrase
                            
        if not audio_data:
            return ""
            
        audio = np.concatenate(audio_data, axis=0)

    except sd.PortAudioError as e:
        raise RuntimeError(f"Impossible d'accéder au microphone (vérifie les permissions ou les branchements) : {e}") from e
    except Exception as e:
        raise RuntimeError(f"Erreur lors de l'enregistrement audio : {e}") from e

    # Sauvegarde temporaire au format WAV (requis par Whisper)
    with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
        tmp_path = Path(tmp.name)
        sf.write(tmp_path, audio, SAMPLE_RATE)

    try:
        # Chargement du modèle Whisper (mis en cache après la 1ère fois)
        model = whisper.load_model(WHISPER_MODEL)

        # Transcription
        result = model.transcribe(
            str(tmp_path),
            language=WHISPER_LANGUAGE,
            fp16=False,  # fp16=False pour compatibilité CPU
        )
        texte = result.get("text", "").strip()
        print(f"📝 Transcrit : {texte}")
        return texte

    except Exception as e:
        raise RuntimeError(f"Erreur de transcription Whisper : {e}") from e

    finally:
        # Nettoyage du fichier temporaire
        tmp_path.unlink(missing_ok=True)


# ══════════════════════════════════════════════════════════════════
# TTS — SYNTHÈSE VOCALE  TEXTE → AUDIO  (Coqui TTS)
# ══════════════════════════════════════════════════════════════════

def parler(texte: str) -> None:
    """
    Synthétise et joue un texte à voix haute avec Coqui TTS
    (modèle open-source qui tourne localement, aucune API requise).

    Args:
        texte (str): Le texte à prononcer.

    Raises:
        ImportError: Si TTS ou sounddevice ne sont pas installés.
        RuntimeError: En cas d'erreur de synthèse ou de lecture audio.

    Exemple:
        parler("Bonjour ! Comment puis-je t'aider ?")
    """
    if not texte or not texte.strip():
        return  # Rien à dire

    try:
        import numpy as np
        import sounddevice as sd
        import soundfile as sf
        from TTS.api import TTS
    except ImportError as e:
        raise ImportError(
            "Modules manquants pour le TTS. Installe-les avec :\n"
            "  pip install TTS sounddevice soundfile numpy"
        ) from e

    print("🔊 Synthèse vocale...")

    try:
        # Initialise le moteur TTS (modèle mis en cache après la 1ère fois)
        tts = TTS(model_name=COQUI_MODEL, progress_bar=False)

        # Génération dans un fichier temporaire WAV
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
            tmp_path = Path(tmp.name)

        tts.tts_to_file(text=texte, file_path=str(tmp_path))

        # Lecture du fichier audio généré
        data, samplerate = sf.read(str(tmp_path))
        sd.play(data, samplerate)
        sd.wait()  # Attend la fin de la lecture

    except Exception as e:
        raise RuntimeError(f"Erreur de synthèse Coqui TTS : {e}") from e

    finally:
        # Nettoyage du fichier temporaire
        if "tmp_path" in locals():
            tmp_path.unlink(missing_ok=True)

# ══════════════════════════════════════════════════════════════════
# TTS ASYNCHRONE — FILE D'ATTENTE POUR LE TEMPS RÉEL
# ══════════════════════════════════════════════════════════════════

import queue
import threading

tts_queue = queue.Queue()
_tts_worker_thread = None

def _tts_worker():
    import sounddevice as sd
    import soundfile as sf
    from TTS.api import TTS
    
    tts = None
    try:
        # Initialize TTS once for the worker
        tts = TTS(model_name=COQUI_MODEL, progress_bar=False)
    except Exception as e:
        print(f"Erreur d'initialisation TTS (worker): {e}")
        return

    while True:
        texte = tts_queue.get()
        if texte is None:  # signal d'arrêt
            break
            
        if not texte.strip():
            tts_queue.task_done()
            continue
            
        print(f"🔊 Synthèse: {texte}")
        try:
            with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as tmp:
                tmp_path = Path(tmp.name)

            tts.tts_to_file(text=texte, file_path=str(tmp_path))
            
            data, fs = sf.read(str(tmp_path))
            sd.play(data, fs)
            sd.wait()
        except Exception as e:
            print(f"[Erreur] Synthèse ou lecture asynchrone : {e}")
        finally:
            tmp_path.unlink(missing_ok=True)
            tts_queue.task_done()

def demarrer_tts_async():
    global _tts_worker_thread
    if _tts_worker_thread is None or not _tts_worker_thread.is_alive():
        _tts_worker_thread = threading.Thread(target=_tts_worker, daemon=True)
        _tts_worker_thread.start()

def parler_async(texte: str):
    """
    Ajoute un texte à la file d'attente pour être synthétisé et lu
    en arrière-plan par le worker TTS.
    """
    demarrer_tts_async()
    tts_queue.put(texte)

def attendre_fin_tts():
    """
    Bloque jusqu'à ce que tous les textes dans la file d'attente
    aient été synthétisés et lus.
    """
    tts_queue.join()
