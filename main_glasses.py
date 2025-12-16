import cv2
from camera_engine import PiCameraStream
import face_recognition
from ultralytics import YOLO
from gtts import gTTS
import sys
import os
import threading
import numpy as np
import easyocr
import time
import webbrowser
import speech_recognition as sr
import queue
import re

# --- Configuration ---
os.environ["KMP_DUPLICATE_LIB_OK"] = "TRUE"

# Translations
TRANSLATION_DICT = {
    "person": "kişi", "cell phone": "telefon", "book": "kitap",
    "laptop": "bilgisayar", "mouse": "fare", "keyboard": "klavye",
    "chair": "sandalye", "bottle": "şişe", "cup": "bardak",
    "table": "masa", "pen": "kalem", "tv": "televizyon",
    "remote": "kumanda", "spoon": "kaşık", "fork": "çatal",
    "knife": "bıçak"
}

# Static Audio Cache
AUDIO_CACHE = {
    "scanning": "cache_scanning.mp3",
    "currency_scan": "cache_currency_scan.mp3", # New
    "no_text": "cache_no_text.mp3",
    "no_money": "cache_no_money.mp3", # New
    "error": "cache_error.mp3",
    "too_short": "cache_too_short.mp3"
}

class VoiceManager:
    """
    Handles text-to-speech with caching for static messages to improve speed.
    """
    def __init__(self):
        self.queue = queue.Queue()
        self.is_speaking = False
        self._ensure_cache()
        threading.Thread(target=self._worker, daemon=True).start()

    def _ensure_cache(self):
        """Pre-generates common audio files to avoid network lag."""
        if not os.path.exists("audio_cache"):
            os.makedirs("audio_cache")
        
        messages = {
            "scanning": "Okuyorum...",
            "currency_scan": "Parayı kontrol ediyorum...",
            "no_text": "Yazı göremedim.",
            "no_money": "Para tanıyamadım.",
            "error": "Bir hata oluştu.",
            "too_short": "Yazı anlaşılamadı."
        }
        
        print("🔊 Checking audio cache...")
        for key, text in messages.items():
            path = os.path.join("audio_cache", f"{key}.mp3")
            if not os.path.exists(path):
                print(f"   Generating: {key}...")
                try:
                    tts = gTTS(text=text, lang='tr', slow=False)
                    tts.save(path)
                except Exception as e:
                    print(f"   ⚠️ Could not cache {key}: {e}")
            AUDIO_CACHE[key] = path

    def speak(self, text, lang='tr', use_cache_key=None):
        """Adds text to the speech queue. Priority to cached files."""
        if not text and not use_cache_key:
            return
        
        # If it's a static message, prioritize it
        if use_cache_key and use_cache_key in AUDIO_CACHE:
            path = AUDIO_CACHE[use_cache_key]
            if os.path.exists(path):
                print(f"🗣️  Playing Cached: {use_cache_key}")
                self.queue.put(("__FILE__", path))
                return

        print(f"🗣️  Queueing: {text}")
        self.queue.put((text, lang))

    def _worker(self):
        while True:
            data, lang = self.queue.get()
            if data:
                self.is_speaking = True
                try:
                    if data == "__FILE__":
                        # Play existing file
                        os.system(f"mpg123 -o pulse -q {lang}") # lang arg holds the path here
                    else:
                        # Generate new file
                        filename = f"temp_speech_{int(time.time())}.mp3"
                        tts = gTTS(text=data, lang=lang, slow=False)
                        tts.save(filename)
                        os.system(f"mpg123 -o pulse -q {filename}")
                        if os.path.exists(filename):
                            os.remove(filename)
                except Exception as e:
                    print(f"❌ Sound Error: {e}")
                finally:
                    self.is_speaking = False
            self.queue.task_done()
    
    def stop(self):
        """Clears the queue and stops current speech if possible."""
        # Clear queue
        with self.queue.mutex:
            self.queue.queue.clear()
        
        # Kill mpg123
        os.system("pkill mpg123")
        self.is_speaking = False
        print("🛑 Speech Stopped.")

class VoiceCommandManager:
    def __init__(self, voice_manager):
        self.voice = voice_manager
        self.recognizer = sr.Recognizer()
        self.is_listening = False
        
    def listen_and_process(self):
        if self.is_listening: return
        self.is_listening = True
        
        try:
            print("🎤 Listening for command...")
            self.voice.speak("Dinliyorum...", use_cache_key="listening")
            
            # Record using arecord (Robust for RPi without PyAudio)
            filename = "temp_command.wav"
            # Record 3 seconds, CD quality
            cmd = ["arecord", "-D", "plughw:1,0", "-d", "3", "-f", "cd", filename]
            # Try default device if specific one fails or just use default first
            cmd_default = ["arecord", "-d", "3", "-f", "cd", filename]
            
            # Try recording
            ret = os.system(" ".join(cmd_default))
            if ret != 0:
                print("⚠️ arecord failed, trying default...")
                
            if not os.path.exists(filename):
                print("❌ Audio recording failed.")
                self.voice.speak("Ses alınamadı.")
                return

            # Recognize
            with sr.AudioFile(filename) as source:
                audio_data = self.recognizer.record(source)
                
            try:
                # Turkish Recognition
                text = self.recognizer.recognize_google(audio_data, language="tr-TR")
                print(f"🗣️ Heard: {text}")
                
                self._execute_command(text.lower())
                
            except sr.UnknownValueError:
                print("⚠️ Could not understand audio")
                self.voice.speak("Anlayamadım.")
            except sr.RequestError as e:
                print(f"⚠️ Google Speech Error: {e}")
                self.voice.speak("Bağlantı hatası.")
                
        except Exception as e:
            print(f"❌ Voice Command Error: {e}")
            self.voice.speak("Hata oluştu.")
        finally:
            self.is_listening = False
            if os.path.exists("temp_command.wav"):
                os.remove("temp_command.wav")

    def _execute_command(self, text):
        if "ara" in text or "arama" in text:
            # Extract name? Complex. Just dummy for now.
            # Example: "Ahmet'i ara"
            self.voice.speak(f"Aranıyor: {text.replace('ara', '').strip()}")
        elif "mesaj" in text:
            self.voice.speak("Mesaj gönderiliyor...")
        elif "market" in text or "bakkal" in text:
            self.voice.speak("En yakın market açılıyor.")
            url = "https://www.google.com/search?q=en+yakın+market"
            webbrowser.open(url)
        else:
            self.voice.speak(f"Anlaşıldı: {text}")

    def run(self):
        threading.Thread(target=self.listen_and_process, daemon=True).start()

class CurrencyMatcher:
    def __init__(self):
        self.sift = cv2.SIFT_create()
        self.template_descriptors = []
        self.template_values = []
        # Store keypoints for verification if needed, or just descriptors
        self.template_keypoints = [] 
        
        # FLANN Matcher Settings
        FLANN_INDEX_KDTREE = 1
        index_params = dict(algorithm=FLANN_INDEX_KDTREE, trees=5)
        search_params = dict(checks=50)
        self.matcher = cv2.FlannBasedMatcher(index_params, search_params)
        
        self.has_templates = False
        self._load_templates()

    def _load_templates(self):
        template_dir = "currency_templates"
        if not os.path.exists(template_dir):
            print("⚠️ Warning: 'currency_templates' folder not found.")
            return

        print("💰 Loading Currency Templates (Indexed)...")
        files = [f for f in os.listdir(template_dir) if f.endswith(".jpg")]
        
        for f in files:
            try:
                path = os.path.join(template_dir, f)
                img = cv2.imread(path, 0)
                if img is None: continue
                
                kp, des = self.sift.detectAndCompute(img, None)
                if des is not None:
                    raw_name = os.path.splitext(f)[0]
                    val = raw_name.split('_')[0]
                    
                    self.template_descriptors.append(des)
                    self.template_values.append(val)
                    self.template_keypoints.append(kp)
                    print(f"   Indexed: {val} TL ({f})")
            except Exception as e:
                print(f"   ❌ Error loading {f}: {e}")

        if self.template_descriptors:
            # Train the matcher with all descriptors
            self.matcher.add(self.template_descriptors)
            self.matcher.train()
            self.has_templates = True
            print(f"✅ Trained FLANN index with {len(self.template_descriptors)} templates.")
        else:
            print("⚠️ NO CURRENCY TEMPLATES FOUND!")

    def match(self, target_gray_img):
        if not self.has_templates:
            return None
            
        kp_target, des_target = self.sift.detectAndCompute(target_gray_img, None)
        if des_target is None or len(des_target) < 10:
            return None
            
        # 1. Match all descriptors against entire index
        try:
            matches = self.matcher.knnMatch(des_target, k=2)
        except Exception as e:
            print(f"Matcher Error: {e}")
            return None

        # 2. Filter good matches (Lowe's Ratio Test)
        good_matches = []
        for m, n in matches:
            if m.distance < 0.80 * n.distance: # Relaxed from 0.75
                good_matches.append(m)
        
        if len(good_matches) < 6: # Relaxed from 8
            return None

        # 3. Vote for best template
        # m.imgIdx tells us which template (0 to N-1) it matched
        votes = {}
        match_by_img_idx = {}
        
        for m in good_matches:
            img_idx = m.imgIdx
            if img_idx not in votes:
                votes[img_idx] = 0
                match_by_img_idx[img_idx] = []
            votes[img_idx] += 1
            match_by_img_idx[img_idx].append(m)
            
        # Find winner
        best_img_idx = max(votes, key=votes.get)
        vote_count = votes[best_img_idx]
        
        if vote_count < 6: # Relaxed from 10
            return None
            
        # 4. Geometric Verification (Homography) on the winner
        template_kp = self.template_keypoints[best_img_idx]
        good_for_winner = match_by_img_idx[best_img_idx]
        
        src_pts = np.float32([template_kp[m.trainIdx].pt for m in good_for_winner]).reshape(-1, 1, 2)
        dst_pts = np.float32([kp_target[m.queryIdx].pt for m in good_for_winner]).reshape(-1, 1, 2)
        
        M, mask = cv2.findHomography(src_pts, dst_pts, cv2.RANSAC, 5.0)
        
        if M is not None:
            inliers = np.sum(mask)
            if inliers > 6: # Relaxed from 10
                val = self.template_values[best_img_idx]
                return val
                
        return None

class SmartGlassesAssistant:
    def __init__(self):
        print("\n🚀 Initializing Smart Glasses System...")
        
        self.voice = VoiceManager()
        self.commander = VoiceCommandManager(self.voice) # New
        
        print("1️⃣  Loading OCR (Reader - Turkish Optimized)...")
        self.reader = easyocr.Reader(['tr', 'en'], gpu=False) 
        
        # ... (Rest of init)
        # Import Hailo (Lazy import to avoid startup crash if missing)
        try:
            sys.path.append('/usr/lib/python3/dist-packages')
            from hailo_manager import HailoObjectDetector
            print("2️⃣  Loading YOLO (Hailo AI Hat - Fast)...")
            self.model = HailoObjectDetector()
        except Exception as e:
            print(f"⚠️ Hailo Failed ({e}), falling back to CPU Nano...")
            self.model = YOLO('yolov8n.pt')

        print("3️⃣  Loading Known Faces...")
        self.known_encodings = []
        self.known_names = []
        self._load_faces()
        
        print("4️⃣  Loading Currency Matcher (AI + SIFT)...")
        self.currency_matcher = CurrencyMatcher()
        # Load CPU trained model for Currency
        try:
            self.currency_model = YOLO('runs/detect/currency_yolo/weights/best.pt')
            print("   ✅ Loaded Custom Currency Model (CPU)")
        except:
            print("   ⚠️ Custom model not found, using SIFT only.")
            self.currency_model = None

        self.cap = None
        self.roi = None # (x1, y1, x2, y2)
        
        # State for Freeze Frame
        self.is_currency_processing = False
        self.frozen_frame = None
        self.is_reading_active = False 
        
        # Threading Events
        self.trigger_currency = threading.Event()
        self.trigger_read = threading.Event() 
        self.currency_result = None

    def _load_faces(self):
        folder = "known_faces"
        if not os.path.exists(folder):
            os.makedirs(folder)
            return
        for file in os.listdir(folder):
            if file.endswith(('.jpg', '.png', '.jpeg')):
                try:
                    path = os.path.join(folder, file)
                    img = face_recognition.load_image_file(path)
                    encs = face_recognition.face_encodings(img)
                    if encs:
                        self.known_encodings.append(encs[0])
                        self.known_names.append(os.path.splitext(file)[0])
                except:
                    pass

    def preprocess_for_ocr(self, frame):
        # 1. Grayscale
        gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
        
        # 2. Upscale (2x) to help with small text
        # INTER_CUBIC is slower but better for text quality than LINEAR
        scale = 2.0
        upscaled = cv2.resize(gray, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
        
        # 3. Sharpening to define edges of small letters
        kernel = np.array([[-1,-1,-1], [-1,9,-1], [-1,-1,-1]])
        sharpened = cv2.filter2D(upscaled, -1, kernel)
        
        # 4. Global Contrast Normalization (Optional, but helps with lighting)
        # norm_img = np.zeros(sharpened.shape)
        # normalized = cv2.normalize(sharpened, norm_img, 0, 255, cv2.NORM_MINMAX)
        
        return sharpened

    def describe_scene(self, frame, results, face_names):
        detected_objects = []
        person_count = 0
        
        for r in results:
            for box in r.boxes:
                cls_id = int(box.cls[0])
                conf = float(box.conf[0])
                if conf > 0.4: 
                    en_name = self.model.names[cls_id]
                    if en_name == "person":
                        person_count += 1
                    else:
                        tr_name = TRANSLATION_DICT.get(en_name, en_name)
                        detected_objects.append(tr_name)

        msg_parts = []
        
        if face_names:
            unique_faces = list(set(face_names))
            known_people = [n for n in unique_faces if n != "Bilinmeyen"]
            
            if known_people:
                msg_parts.append(f"{', '.join(known_people)} görüntüde.")
            
            if person_count > len(known_people):
                remaining = person_count - len(known_people)
                if remaining > 0:
                     msg_parts.append(f"Ayrıca {remaining} kişi daha var.")
            elif not known_people and person_count > 0:
                 msg_parts.append(f"Ortamda {person_count} kişi var.")
        else:
            if person_count > 0:
                msg_parts.append(f"Ortamda {person_count} kişi görüyorum.")

        if detected_objects:
            from collections import Counter
            counts = Counter(detected_objects)
            obj_desc = []
            for name, count in counts.most_common(3):
                obj_desc.append(f"{count} {name}")
            
            if obj_desc:
                msg_parts.append(f"Ayrıca: {', '.join(obj_desc)}.")

        if not msg_parts:
            return "Hiçbir şey göremiyorum."
            
        return " ".join(msg_parts)

    def identify_currency(self, frame):
        """
        Analyzes frame for Turkish Banknotes.
        Returns the message string or None.
        """
        # --- Option A: Custom Deep Learning Classifier (Best) ---
        if self.currency_model:
            # Predict
            results = self.currency_model.predict(frame, verbose=False, conf=0.50)
            
            if results and len(results) > 0:
                res = results[0]
                
                # Check for Detections (Boxes) instead of Classification (Probs)
                if len(res.boxes) > 0:
                    # Get highest confidence detection
                    best_box = max(res.boxes, key=lambda x: x.conf[0])
                    conf = float(best_box.conf[0])
                    cls_id = int(best_box.cls[0])
                    cls_name = res.names[cls_id]
                    
                    # Extract value (e.g., "100 TL" -> "100")
                    # Assuming class names are like "100 TL", "50 TL"
                    val_str = cls_name.split()[0] 
                    
                    print(f"💰 AI DETECT: {cls_name} ({conf:.2f})")

                    # High Confidence -> Trust immediately
                    if conf > 0.85:
                        msg = f"{val_str} Türk Lirası"
                        return msg
                        
                    # Medium Confidence -> Verify with SIFT (Hybrid)
                    elif conf > 0.60:
                        print(f"   ⚠️ Medium confidence, verifying with SIFT...")
                        # Run SIFT only if templates exist
                        if self.currency_matcher.has_templates:
                            # SIFT logic below will run if we continue or return None here
                            # Let's fallback to SIFT logic below but pass a hint effectively?
                            # For simplicity: If SIFT finds ANYTHING, we prefer SIFT's result.
                            # If SIFT fails, we return this AI result if > 0.75?
                            pass # Fall through to SIFT
                        else:
                            # No SIFT templates, so just trust AI if > 0.70
                            if conf > 0.70:
                                return f"{val_str} Türk Lirası"

        # --- Option B: SIFT Feature Matching (Fallback) ---
        # Guard against bad input
        if frame is None or frame.size == 0:
            print("⚠️ identify_currency received empty frame.")
            return None

        if not self.currency_matcher.has_templates:
              print("⚠️ No templates for SIFT.")
              return "Para tanıtılmamış"
        
        try:
            # 1. Full Resolution & Grayscale
            gray = cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY)
            
            # 2. Apply CLAHE (Contrast Enhancement)
            clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8,8))
            enhanced_gray = clahe.apply(gray)

            # 3. Check All 4 Orientations + Mirror
            rotations = [
                (enhanced_gray, "0 deg"), 
                (cv2.rotate(enhanced_gray, cv2.ROTATE_90_CLOCKWISE), "90 deg"),
                (cv2.rotate(enhanced_gray, cv2.ROTATE_180), "180 deg"),
                (cv2.rotate(enhanced_gray, cv2.ROTATE_90_COUNTERCLOCKWISE), "270 deg")
            ]
            
            for img_rot, angle in rotations:
                # Check Normal
                val = self.currency_matcher.match(img_rot)
                if val:
                    msg = f"{val} Türk Lirası"
                    print(f"💰 RESULT ({angle}): {msg}")
                    return msg
                
                # Check Mirrored (Flip)
                flipped = cv2.flip(img_rot, 1)
                val = self.currency_matcher.match(flipped)
                if val:
                    msg = f"{val} Türk Lirası"
                    print(f"💰 RESULT ({angle} Mirrored): {msg}")
                    return msg
            
            return None
            
        except Exception as e:
            print(f"❌ identify_currency Crash: {e}")
            import traceback
            traceback.print_exc()
            return None

    def read_text(self, frame):
        try:
            h, w = frame.shape[:2]
            start_x, start_y = int(w * 0.2), int(h * 0.3)
            end_x, end_y = int(w * 0.8), int(h * 0.7)
            
            roi = frame[start_y:end_y, start_x:end_x]
            processed_roi = self.preprocess_for_ocr(roi)
            results = self.reader.readtext(processed_roi, detail=0, paragraph=True)
            
            if results:
                full_text = " ".join(results)
                if re.search(r'[a-zA-ZğüşıöçĞÜŞİÖÇ]', full_text) and len(full_text) > 3:
                    print(f"📜 READ: {full_text}")
                    return full_text
            
            return None
        except Exception as e:
            print(f"❌ OCR Error: {e}")
            return None

    def _obj_det_worker(self):
        while self.running:
            if self.thread_frame is not None:
                frame = self.thread_frame
                # Run YOLO conf=0.35
                results = self.model(frame, verbose=False, conf=0.35)
                self.latest_results = results
                time.sleep(0.01)
            else:
                time.sleep(0.1)

    def _face_rec_worker(self):
        while self.running:
            if self.thread_frame is not None:
                frame = self.thread_frame
                # Face Recognition
                small_frame = cv2.resize(frame, (0, 0), fx=0.25, fy=0.25)
                rgb_small = np.ascontiguousarray(small_frame[:, :, ::-1])
                
                face_locs = face_recognition.face_locations(rgb_small)
                face_encs = face_recognition.face_encodings(rgb_small, face_locs)

                found_faces = []
                for enc in face_encs:
                    matches = face_recognition.compare_faces(self.known_encodings, enc, tolerance=0.5)
                    name = "Bilinmeyen"
                    if True in matches:
                        first_match_index = matches.index(True)
                        name = self.known_names[first_match_index]
                    found_faces.append(name)
                
                self.current_faces = found_faces
            else:
                time.sleep(0.1)

    def _currency_worker(self):
        """Waits for trigger, then runs ONE robust check (Snapshot Mode)."""
        while self.running:
            if self.trigger_currency.wait(timeout=0.1):
                self.trigger_currency.clear()
                
                # Removed delay for instant snapshot since user wants "Quickly"
                # time.sleep(0.5) 
                
                print("💰 Worker: Snapshot & Checking...")
                
                try:
                    if self.thread_frame is not None:
                        # Freeze State was already set in main loop before triggering this
                        image_to_check = self.frozen_frame if self.frozen_frame is not None else self.thread_frame
                        
                        if self.roi:
                            x1, y1, x2, y2 = self.roi
                            # Ensure bounds
                            h, w = image_to_check.shape[:2]
                            x1, x2 = max(0, int(x1)), min(w, int(x2))
                            y1, y2 = max(0, int(y1)), min(h, int(y2))
                            
                            if (x2 - x1) > 10 and (y2 - y1) > 10:
                                image_to_check = image_to_check[y1:y2, x1:x2]
                                print(f"💰 Analyzing ROI: {x2-x1}x{y2-y1}")
                            else:
                                print(f"⚠️ Invalid ROI dimensions: {x2-x1}x{y2-y1}. Using full frame.")
                                # Fallback to center crop or full frame? Full frame is safer
                                image_to_check = self.thread_frame
                        
                        frame_copy = image_to_check.copy()
                        msg = self.identify_currency(frame_copy)
                        
                        if msg:
                            self.voice.speak(msg)
                        else:
                            print("💰 Result: No Money Found.")
                            # DEBUG: Save failed image
                            cv2.imwrite("debug_currency_fail.jpg", frame_copy)
                            print("📸 Saved debug_currency_fail.jpg to check why.")
                            self.voice.speak("Para göremedim.")
                    else:
                         self.voice.speak("Görüntü yok.")
                        
                except Exception as e:
                    print(f"❌ Currency Worker Error: {e}")
                    # REMOVED: self.voice.speak("Hata oluştu.")
                    # Fallback voice
                    self.voice.speak("Para göremedim.")
                
                finally:
                    # Release Freeze
                    self.is_currency_processing = False
                    self.frozen_frame = None

    def _read_text_thread_logic(self, frame):
        """Runs OCR in background. Checks is_reading_active before speaking."""
        try:
            text_msg = self.read_text(frame)
            
            # Check if user cancelled while we were processing
            if not self.is_reading_active:
                print("🛑 OCR finished but reading was cancelled.")
                return

            if text_msg:
                # Prepend "Yazıda:" for context, or just read it
                self.voice.speak(f"Yazıda: {text_msg}")
            else:
                self.voice.speak("Yazı okuyamadım.")
                
        except Exception as e:
            print(f"❌ OCR Thread Error: {e}")
            if self.is_reading_active:
                self.voice.speak("Yazı okuma hatası.")
        finally:
            self.is_reading_active = False

    def run(self):
        # OPTIMIZATION: Use 1280x720 (16:9)
        # 854x480 caused stride issues. 720p is safe 16:9 and handled by threading.
        self.cap = PiCameraStream(width=1280, height=720)
        self.cap.start()
        
        # Give camera a moment to warm up
        time.sleep(2)
        
        if not self.cap.isOpened():
            print("❌ Error: Could not open camera.")
            return

        print("\n🚀 SYSTEM READY (THREADED + FAST CURRENCY)!")
        print("👉 Press 'q' to quit.\n")

        # Threading shared variables
        self.running = True
        self.thread_frame = None
        self.latest_results = None
        self.current_faces = []
        
        # Start Threads
        t1 = threading.Thread(target=self._obj_det_worker, daemon=True)
        t2 = threading.Thread(target=self._face_rec_worker, daemon=True)
        t3 = threading.Thread(target=self._currency_worker, daemon=True)
        t1.start()
        t2.start()
        t3.start()

        frame_count = 0

        try:
            while True:
                ret, frame = self.cap.read()
                if not ret:
                    break
                
                # Update frame for threads
                self.thread_frame = frame.copy()
                
                # --- Visual Freeze Logic ---
                if self.is_currency_processing and self.frozen_frame is not None:
                    display_frame = self.frozen_frame.copy()
                    # Add overlay to indicate freezing
                    cv2.putText(display_frame, "ANALIZ YAPILIYOR...", (50, 50), 
                               cv2.FONT_HERSHEY_SIMPLEX, 1.0, (0, 0, 255), 2)
                else:
                    display_frame = frame.copy()
                
                h, w = display_frame.shape[:2]
            
                # --- Draw Blue Box (Money Zone) ---
                # Center ~60% of screen width
                box_w = int(w * 0.6)
                box_h = int(h * 0.6)
                x1 = (w - box_w) // 2
                y1 = (h - box_h) // 2
                x2 = x1 + box_w
                y2 = y1 + box_h
                
                self.roi = (x1, y1, x2, y2)
                
                # Draw semi-transparent corners or just box
                cv2.rectangle(display_frame, (x1, y1), (x2, y2), (255, 0, 0), 2)
                cv2.putText(display_frame, "PARA ALANI", (x1+10, y1-10), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.7, (255, 0, 0), 2)

                frame_count += 1
                    
                # --- Draw Latest Object Detections ---
                if self.latest_results:
                    res = self.latest_results[0]
                    for box in res.boxes:
                        bx1, by1, bx2, by2 = map(int, box.xyxy[0])
                        cls_id = int(box.cls[0])
                        conf = float(box.conf[0])
                        label = f"{self.model.names[cls_id]} {conf:.2f}"
                        cv2.rectangle(display_frame, (bx1, by1), (bx2, by2), (0, 255, 0), 2)
                        cv2.putText(display_frame, label, (bx1, by1 - 10), 
                                    cv2.FONT_HERSHEY_SIMPLEX, 0.5, (0, 255, 0), 2)

                # --- Draw Latest Faces ---
                y_offset = 50
                for person in self.current_faces:
                    cv2.putText(display_frame, f"Face: {person}", (20, y_offset), 
                                cv2.FONT_HERSHEY_SIMPLEX, 0.8, (0, 255, 0), 2)
                    y_offset += 35

                # --- Draw Reading/Currency Zone ---
                # NOTE: We already drew the specific PARA box above.
                # This old 'Reading/Currency Zone' might be redundant, but keeping UI consistent.
                # Actually, let's remove the redundant rectangle to avoid confusion with our new Blue Box.
                # Or just fix indentation.
                
                # Overlay instructions
                overlay_text = "MANUAL MODE | Keys: 'c' Money, 'r' Read, 'Space' Scan"
                cv2.putText(display_frame, overlay_text, (20, h - 30), 
                           cv2.FONT_HERSHEY_SIMPLEX, 0.6, (0, 0, 255), 2)

                cv2.imshow("Smart Glasses Pro", display_frame)

                key = cv2.waitKey(1) & 0xFF
                if key == ord('q'):
                    break
                    
                # --- Manual Control Buttons ---
                elif key == ord('c'): # Currency
                    print("🔘 Manual Trigger: Currency")
                    
                    # Freeze immediately
                    self.frozen_frame = frame.copy()
                    self.is_currency_processing = True
                    
                    self.voice.speak("Para kontrol ediliyor...")
                    # Async Trigger
                    self.trigger_currency.set()
                
                elif key == ord('r'): # Read Text (Toggle)
                    if self.is_reading_active:
                         print("🛑 Manual Stop: Reading")
                         self.is_reading_active = False
                         self.voice.stop()
                         self.voice.speak("Okuma durduruldu.")
                    else:
                         print("🔘 Manual Trigger: Read Text")
                         self.is_reading_active = True
                         self.voice.speak("Yazı okunuyor...")
                         
                         # Run in thread so loop (and camera) keeps running
                         # This allows us to press 'r' again to stop
                         threading.Thread(target=self._read_text_thread_logic, args=(frame.copy(),), daemon=True).start()

                elif key == ord(' '): # Describe Scene (Space)
                    print("🔘 Manual Trigger: Scene")
                    self.voice.speak("Ortam taranıyor...")
                    # Use existing latest results + fresh describe call logic
                    # To capture "this moment", we could wait for next YOLO result or just use latest.
                    # Using latest is instant.
                    results = self.latest_results if self.latest_results else []
                    scene_msg = self.describe_scene(frame, results, self.current_faces)
                    if scene_msg:
                        self.voice.speak(scene_msg)

                elif key == ord('v'): # Voice Command
                    print("🔘 Manual Trigger: Voice Command")
                    # No speak here, let the manager handle it (async)
                    self.commander.run()

        finally:
            self.running = False
            self.cap.release()
            cv2.destroyAllWindows()
            if t1.is_alive(): t1.join()
            if t2.is_alive(): t2.join()
            if t3.is_alive(): t3.join()

if __name__ == "__main__":
    app = SmartGlassesAssistant()
    app.run()
