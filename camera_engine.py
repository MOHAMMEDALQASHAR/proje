import cv2
import numpy as np
import subprocess
import threading
import time
import os

class PiCameraStream:
    def __init__(self, width=640, height=480, framerate=30):
        self.width = width
        self.height = height
        self.framerate = framerate
        self.frame = None
        self.running = False
        self.process = None
        self.thread = None
        # Calculate buffer size for YUV420 (1.5 bytes per pixel)
        # width * height * 1.5
        self.frame_len = int((width * height * 3) / 2)

    def start(self):
        if self.running:
            return self

        cmd = [
            "rpicam-vid",
            "-t", "0",
            "--inline",
            "--nopreview",
            "--autofocus-mode", "continuous",
            "--autofocus-range", "normal",
            "--codec", "yuv420",
            "--width", str(self.width),
            "--height", str(self.height),
            "--framerate", str(self.framerate),
            "-o", "-"
        ]

        print(f"📷 Starting Camera: {' '.join(cmd)}")
        
        self.process = subprocess.Popen(
            cmd,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=10**8
        )
        
        self.running = True
        self.thread = threading.Thread(target=self._update, daemon=True)
        self.thread.start()
        
        # Warmup
        time.sleep(2.0)
        return self

    def _update(self):
        while self.running and self.process.poll() is None:
            try:
                # Read one full frame (YUV420)
                raw_data = self.process.stdout.read(self.frame_len)
                
                if len(raw_data) != self.frame_len:
                    print("⚠️ Incomplete frame read")
                    if len(raw_data) == 0:
                        break
                    continue
                
                # Convert YUV420 to BGR
                # YUV420 layout in buffer: Y (w*h) + U (w*h/4) + V (w*h/4)
                # But OpenCV cvtColor(..., CV_YUV2BGR_I420) expects this exact layout.
                
                yuv = np.frombuffer(raw_data, dtype=np.uint8).reshape((self.height * 3 // 2, self.width))
                bgr = cv2.cvtColor(yuv, cv2.COLOR_YUV2BGR_I420)
                
                self.frame = bgr
                
            except Exception as e:
                print(f"❌ Camera Thread Error: {e}")
                break
        
        self.running = False
        if self.process:
            self.process.terminate()

    def read(self):
        # Return success, frame (mimic cv2.VideoCapture)
        if self.frame is not None:
            return True, self.frame
        return False, None

    def release(self):
        self.running = False
        if self.thread:
            self.thread.join(timeout=1.0)
        if self.process:
            self.process.terminate()
            try:
                self.process.wait(timeout=1.0)
            except:
                self.process.kill()
        print("📷 Camera Released")

    def isOpened(self):
        return self.running
