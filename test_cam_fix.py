import cv2
import time

def test_gstreamer():
    print("🚀 Testing GStreamer Pipeline for Pi 5...")
    # GStreamer pipeline for libcamera
    gst_pipeline = (
        "libcamerasrc ! "
        "video/x-raw, width=1280, height=720, framerate=30/1 ! "
        "videoconvert ! "
        "appsink"
    )
    
    try:
        cap = cv2.VideoCapture(gst_pipeline, cv2.CAP_GSTREAMER)
        
        if cap.isOpened():
            print("✅ GStreamer Pipeline Opened Successfully!")
            for i in range(5):
                ret, frame = cap.read()
                if ret:
                    print(f"   📸 Frame {i+1} OK: {frame.shape}")
                else:
                    print(f"   ⚠️ Frame {i+1} Failed to read")
            cap.release()
            return True
        else:
            print("❌ Failed to open GStreamer pipeline.")
            return False
            
    except Exception as e:
        print(f"❌ Exception: {e}")
        return False

if __name__ == "__main__":
    test_gstreamer()
