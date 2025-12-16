import os
import shutil
import random

def setup_templates():
    source_root = "temp_dataset/train"
    target_dir = "currency_templates"
    
    if not os.path.exists(target_dir):
        os.makedirs(target_dir)

    denominations = ["5", "10", "20", "50", "100", "200"]
    
    print("📂 Setting up templates from downloaded dataset...")
    
    for val in denominations:
        src_folder = os.path.join(source_root, val)
        if os.path.exists(src_folder):
            # Pick valid images
            files = [f for f in os.listdir(src_folder) if f.endswith(".jpg")]
            if files:
                # Shuffle to get variety if list is ordered
                random.shuffle(files)
                
                # Take up to 5 templates
                for i, src_file in enumerate(files[:5]):
                    src_path = os.path.join(src_folder, src_file)
                    dst_path = os.path.join(target_dir, f"{val}_{i}.jpg")
                    shutil.copy(src_path, dst_path)
                    print(f"   ✅ Installed {val}_{i}.jpg")
            else:
                print(f"   ⚠️ No images found for {val}")
        else:
             print(f"   ❌ Source folder missing: {src_folder}")

if __name__ == "__main__":
    setup_templates()
