import cv2
import time

def test_camera(index):
    print(f"Testing /dev/video{index}...")
    cap = cv2.VideoCapture(index)
    if not cap.isOpened():
        print(f"  ❌ Failed to open /dev/video{index}")
        return False
    
    print(f"  ✅ Opened /dev/video{index}")
    
    # Try reading a few frames
    success_count = 0
    for i in range(5):
        ret, frame = cap.read()
        if ret:
            success_count += 1
            print(f"    📸 Frame {i+1}: Success ({frame.shape})")
        else:
            print(f"    ⚠️ Frame {i+1}: Failed")
        time.sleep(0.1)
            
    cap.release()
    return success_count > 0

print("🔍 Camera Diagnostic Tool")
indices = [0, 1, 2, 10, 20]
working = []

for idx in indices:
    if test_camera(idx):
        working.append(idx)

print("\n--- Summary ---")
if working:
    print(f"✅ Working Cameras Indices: {working}")
else:
    print("❌ No working cameras found with OpenCV.")
