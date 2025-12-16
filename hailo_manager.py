import sys
sys.path.append('/usr/lib/python3/dist-packages')
import numpy as np
import cv2
from hailo_platform import HEF, VDevice, HailoStreamInterface, ConfigureParams, InputVStreamParams, OutputVStreamParams, FormatType, InferVStreams

class HailoObjectDetector:
    def __init__(self, hef_path="/usr/share/hailo-models/yolov8s_h8l.hef"):
        print(f"🧩 Initializing Hailo NPU: {hef_path}")
        self.target = VDevice()
        self.hef = HEF(hef_path)
        
        # Configure Network
        configure_params = ConfigureParams.create_from_hef(self.hef, interface=HailoStreamInterface.PCIe)
        self.network_group = self.target.configure(self.hef, configure_params)[0]
        self.network_group_params = self.network_group.create_params()
        
        # Create Stream Params
        self.input_vstreams_params = InputVStreamParams.make(self.network_group)
        self.output_vstreams_params = OutputVStreamParams.make(self.network_group, format_type=FormatType.FLOAT32)
        
        # Identify Input/Output Names
        self.input_name = self.hef.get_input_vstream_infos()[0].name
        
        # Find the NMS output layer dynamically
        self.output_name = None
        for info in self.hef.get_output_vstream_infos():
            if "nms" in info.name:
                self.output_name = info.name
                print(f"   🎯 Found NMS Output: {self.output_name} {info.shape}")
                break
        
        if not self.output_name:
            # Fallback to first output
            self.output_name = self.hef.get_output_vstream_infos()[0].name
            print(f"   ⚠️ NMS layer not found explicit, using: {self.output_name}")

        self.infer_pipeline = InferVStreams(self.network_group, self.input_vstreams_params, self.output_vstreams_params)
        
        # COCO Class Names
        self.names = {0: 'person', 1: 'bicycle', 2: 'car', 3: 'motorcycle', 4: 'airplane', 5: 'bus', 6: 'train', 7: 'truck', 8: 'boat', 9: 'traffic light', 10: 'fire hydrant', 11: 'stop sign', 12: 'parking meter', 13: 'bench', 14: 'bird', 15: 'cat', 16: 'dog', 17: 'horse', 18: 'sheep', 19: 'cow', 20: 'elephant', 21: 'bear', 22: 'zebra', 23: 'giraffe', 24: 'backpack', 25: 'umbrella', 26: 'handbag', 27: 'tie', 28: 'suitcase', 29: 'frisbee', 30: 'skis', 31: 'snowboard', 32: 'sports ball', 33: 'kite', 34: 'baseball bat', 35: 'baseball glove', 36: 'skateboard', 37: 'surfboard', 38: 'tennis racket', 39: 'bottle', 40: 'wine glass', 41: 'cup', 42: 'fork', 43: 'knife', 44: 'spoon', 45: 'bowl', 46: 'banana', 47: 'apple', 48: 'sandwich', 49: 'orange', 50: 'broccoli', 51: 'carrot', 52: 'hot dog', 53: 'pizza', 54: 'donut', 55: 'cake', 56: 'chair', 57: 'couch', 58: 'potted plant', 59: 'bed', 60: 'dining table', 61: 'toilet', 62: 'tv', 63: 'laptop', 64: 'mouse', 65: 'remote', 66: 'keyboard', 67: 'cell phone', 68: 'microwave', 69: 'oven', 70: 'toaster', 71: 'sink', 72: 'refrigerator', 73: 'book', 74: 'clock', 75: 'vase', 76: 'scissors', 77: 'teddy bear', 78: 'hair drier', 79: 'toothbrush'}

    def __call__(self, frame, conf=0.5, verbose=False):
        """
        Runs inference and returns a list containing a Results object.
        Compatible with Ultralytics API.
        """
        h, w = frame.shape[:2]
        
        # Preprocess
        resized = cv2.resize(frame, (640, 640))
        input_data = np.expand_dims(resized, axis=0).astype(np.uint8)
        
        # Infer
        with self.infer_pipeline as pipeline:
            # Pass dictionary mapping
            raw_results = pipeline.infer({self.input_name: input_data})
            
            # Extract NMS Output
            # Expected Shape: (Batch, Classes, 5, MaxDets) ?? or (Classes, 5, MaxDets)?
            # Based on VStream Info: (80, 5, 100)
            output = raw_results[self.output_name]
            
            # Handle Batch Dimension if present (1, 80, 5, 100)
            if output.ndim == 4:
                output = output[0] # Take first item in batch
            
            # Parse (80, 5, 100)
            # data structure: [Class ID][(ymin, xmin, ymax, xmax, score)][Detection Index]
            
            detected_boxes = []
            
            # Iterate through classes and detections
            # Optimization: Use numpy vectorization if possible, but 80 loop is okay for now
            # Actually, let's look for any score > conf
            # output[:, 4, :] is (80, 100) score matrix
            
            scores = output[:, 4, :] # Shape (80, 100)
            
            # Find indices where score > conf
            cls_indices, det_indices = np.where(scores > conf)
            
            for cls_idx, det_idx in zip(cls_indices, det_indices):
                score = float(scores[cls_idx, det_idx])
                
                # Get Box (y, x, y, x) -> standard is usually output[cls, 0:4, det]
                # Check mapping: 0:ymin, 1:xmin, 2:ymax, 3:xmax?
                box_raw = output[cls_idx, 0:4, det_idx]
                ymin, xmin, ymax, xmax = box_raw
                
                # Scale back to original image
                x1 = xmin * w
                y1 = ymin * h
                x2 = xmax * w
                y2 = ymax * h
                
                # Create Box Object compatible with main.py
                detected_boxes.append(HailoBox(x1, y1, x2, y2, score, cls_idx))

            return [HailoResult(detected_boxes, self.names)]

class HailoBox:
    def __init__(self, x1, y1, x2, y2, conf, cls_id):
        self.xyxy = np.array([[x1, y1, x2, y2]])
        self.conf = np.array([conf])
        self.cls = np.array([cls_id])

class HailoResult:
    def __init__(self, boxes, names):
        self.boxes = boxes
        self.names = names
