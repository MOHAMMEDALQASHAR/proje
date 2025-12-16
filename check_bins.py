import shutil

executables = ['libcamera-vid', 'rpicam-vid', 'libcamera-still', 'rpicam-still']
print("🔍 Checking for camera executables:")
for app in executables:
    path = shutil.which(app)
    if path:
        print(f"  ✅ Found: {app} at {path}")
    else:
        print(f"  ❌ Not found: {app}")
