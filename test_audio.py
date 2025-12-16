from gtts import gTTS
import os

print("🔊 Audio Test Script")
print("Generating test sound...")
tts = gTTS(text="Merhaba, ses kontrolü yapılıyor. Bluetooth kulaklık testi.", lang='tr')
tts.save("test_audio.mp3")

print("▶️ Playing via PulseAudio (Bluetooth/System Default)...")
ret = os.system("mpg123 -o pulse -q test_audio.mp3")

if ret == 0:
    print("✅ Command executed successfully.")
else:
    print(f"❌ Command failed with code {ret}")

print("\nDid you hear the voice?")
print("1. Yes -> Everything is good.")
print("2. No -> Check Bluetooth connection in taskbar.")
