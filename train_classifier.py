from ultralytics import YOLO
import os

def train_classifier():
    dataset_path = os.path.abspath("datasets/currency_cls")
    
    if not os.path.exists(dataset_path):
        print("❌ Dataset not found. Run prepare_classification_data.py first.")
        return

    print("🧠 Starting YOLOv8 Classification Training...")
    print(f"   Dataset: {dataset_path}")
    
    # Load Pretrained CLASSIFIER model
    model = YOLO('yolov8n-cls.pt') 

    # Train
    results = model.train(
        data=dataset_path,
        epochs=10, # 10 epochs is likely enough for such a huge, augmented dataset
        imgsz=224, # Standard for classification
        batch=32,
        name='currency_cls'
    )
    
    print("✅ Training Complete!")
    print(f"   Best Model saved to: {results.save_dir}/weights/best.pt")

if __name__ == "__main__":
    train_classifier()
