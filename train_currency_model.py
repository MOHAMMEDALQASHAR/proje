from ultralytics import YOLO
import os
import yaml

def train_model():
    # 1. Create data.yaml - SKIPPED, already created by prepare script
    dataset_path = os.path.abspath("datasets/currency_new") # UPDATED
    yaml_path = f"{dataset_path}/data.yaml"
    
    if not os.path.exists(yaml_path):
        print(f"❌ Error: {yaml_path} not found. Run preparation script first.")
        return

    print("🚀 Starting YOLOv8 Training...")
    print(f"   Dataset: {dataset_path}")
    
    # 2. Load Model (Small for good accuracy + memory efficiency with 6000 images)
    model = YOLO('yolov8s.pt') # Small model - balanced accuracy & memory

    # 3. Train with 12 epochs for high accuracy - Memory optimized
    results = model.train(
        data=yaml_path,
        epochs=12, # 12 epochs for precision with 6000 images
        imgsz=416, # Reduced for memory efficiency
        batch=4, # Small batch for Raspberry Pi memory
        cache=False, # Don't cache to disk - saves memory
        name='currency_yolo',
        exist_ok=True, # Overwrite existing run
        patience=50, # Early stopping patience
        workers=2 # Limit workers for memory
    )
    
    print("✅ Training Complete!")
    print(f"   Best Model saved to: {results.save_dir}/weights/best.pt")

if __name__ == "__main__":
    train_model()
