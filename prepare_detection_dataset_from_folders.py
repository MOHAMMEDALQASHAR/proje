import os
import shutil
import random
import glob
import yaml

# --- Configuration ---
SOURCE_DIR = "Turkish Lira"
DEST_DIR = "datasets/currency_new"
SPLIT_RATIO = 0.85
LIMIT_PER_CLASS = None # Use ALL images for maximum accuracy 


# Map folder names to Class IDs
CLASS_MAP = {
    "5": 0,
    "10": 1,
    "20": 2,
    "50": 3,
    "100": 4,
    "200": 5
}

NAMES_DICT = {
    0: '5 TL',
    1: '10 TL',
    2: '20 TL',
    3: '50 TL',
    4: '100 TL',
    5: '200 TL'
}

def prepare_detection_dataset():
    if not os.path.exists(SOURCE_DIR):
        print(f"❌ Source folder '{SOURCE_DIR}' not found!")
        return

    print(f"🚀 Converting '{SOURCE_DIR}' to YOLO Detection Object Format...")
    
    # 1. Setup Directories
    if os.path.exists(DEST_DIR):
        print(f"   ⚠️ Cleaning existing {DEST_DIR}...")
        shutil.rmtree(DEST_DIR)
    
    for split in ['train', 'val']:
        os.makedirs(os.path.join(DEST_DIR, split, "images"), exist_ok=True)
        os.makedirs(os.path.join(DEST_DIR, split, "labels"), exist_ok=True)

    # 2. Process each class folder
    total_images = 0
    
    # We iterate over our known map keys to ensure we only get valid folders
    for folder_name, class_id in CLASS_MAP.items():
        src_cls_path = os.path.join(SOURCE_DIR, folder_name)
        
        if not os.path.exists(src_cls_path):
            print(f"   ⚠️ Warning: Folder for {folder_name} TL not found at {src_cls_path}")
            continue

        print(f"   Processing {folder_name} TL (Class {class_id})...")
        
        # Get all images
        images = []
        for ext in ['*.png', '*.jpg', '*.jpeg', '*.PNG', '*.JPG']:
            images.extend(glob.glob(os.path.join(src_cls_path, ext)))
            
        random.shuffle(images)
        
        # Limit for speed if requested
        if LIMIT_PER_CLASS is not None and len(images) > LIMIT_PER_CLASS:
            print(f"   ⚠️ Limiting {folder_name} TL to {LIMIT_PER_CLASS} images (Original: {len(images)})...")
            images = images[:LIMIT_PER_CLASS]
        else:
            print(f"   ℹ️ Using all {len(images)} images for {folder_name} TL")
        
        split_idx = int(len(images) * SPLIT_RATIO)
        train_imgs = images[:split_idx]
        val_imgs = images[split_idx:]
        
        # Process Splits
        for split, imgs in [('train', train_imgs), ('val', val_imgs)]:
            for img_path in imgs:
                basename = os.path.basename(img_path)
                name_root = os.path.splitext(basename)[0]
                
                # 1. Copy Image
                dest_img_path = os.path.join(DEST_DIR, split, "images", basename)
                shutil.copy(img_path, dest_img_path)
                
                # 2. Create Label File
                # Format: class_id center_x center_y width height (All normalized)
                # Since we assume full image is the object: 0.5 0.5 1.0 1.0
                dest_label_path = os.path.join(DEST_DIR, split, "labels", f"{name_root}.txt")
                with open(dest_label_path, 'w') as f:
                    f.write(f"{class_id} 0.5 0.5 1.0 1.0\n")
        
        total_images += len(images)
        print(f"     -> {len(train_imgs)} Train, {len(val_imgs)} Val")

    # 3. Create data.yaml
    print("   📝 Creating data.yaml...")
    data_yaml = {
        'path': os.path.abspath(DEST_DIR),
        'train': 'train/images',
        'val': 'val/images',
        'names': NAMES_DICT
    }
    
    with open(os.path.join(DEST_DIR, "data.yaml"), 'w') as f:
        yaml.dump(data_yaml, f)

    print(f"\n✅ Dataset Conversion Complete! Total Images: {total_images}")
    print(f"   Output: {DEST_DIR}/data.yaml")

if __name__ == "__main__":
    prepare_detection_dataset()
