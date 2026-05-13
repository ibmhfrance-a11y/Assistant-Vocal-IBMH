from TTS.api import TTS
try:
    tts = TTS("tts_models/fr/mai/tacotron2-DDC", progress_bar=False)
    tts.tts_to_file("Ceci est un test", file_path="test.wav")
except Exception as e:
    import traceback
    traceback.print_exc()
