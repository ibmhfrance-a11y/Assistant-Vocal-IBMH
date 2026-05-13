import sounddevice as sd
try:
    device_info = sd.query_devices(sd.default.device[0], 'input')
    actual_sample_rate = int(device_info['default_samplerate'])
    print(f"Default input device sample rate: {actual_sample_rate}")
    audio = sd.rec(
        int(1 * actual_sample_rate),
        samplerate=actual_sample_rate,
        channels=1,
        dtype="float32",
    )
    sd.wait()
    print("Recording succeeded!")
except Exception as e:
    import traceback
    traceback.print_exc()
