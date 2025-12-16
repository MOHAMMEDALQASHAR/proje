import sys
sys.path.append('/usr/lib/python3/dist-packages')

import numpy as np
import os
from hailo_platform import HEF, VDevice, HailoStreamInterface, ConfigureParams, InputVStreamParams, OutputVStreamParams, FormatType, InferVStreams

hef_path = "/usr/share/hailo-models/yolov8s_h8l.hef"
target = VDevice()
hef = HEF(hef_path)
configure_params = ConfigureParams.create_from_hef(hef, interface=HailoStreamInterface.PCIe)
network_group = target.configure(hef, configure_params)[0]

input_vstreams_params = InputVStreamParams.make(network_group)
output_vstreams_params = OutputVStreamParams.make(network_group)

# Batch size might be implied as 1
input_data = np.random.randint(0, 255, (1, 640, 640, 3)).astype(np.uint8)
input_data = np.ascontiguousarray(input_data)


# Try identifying the correct key
print("Input VStream Params keys:", input_vstreams_params.keys())
input_name = list(input_vstreams_params.keys())[0]
print(f"Using Input Name from params: {input_name}")

# Check output stream info
print("--- Output VStream Infos ---")
for info in hef.get_output_vstream_infos():
    print(f"Name: {info.name}, Shape: {info.shape}, Format: {info.format}")
print("----------------------------")

# Prepare data
input_data = np.random.randint(0, 255, (1, 640, 640, 3)).astype(np.uint8)
input_data = np.ascontiguousarray(input_data)
print(f"Input Data: Shape={input_data.shape}, Dtype={input_data.dtype}, Bytes={input_data.nbytes}")

with InferVStreams(network_group, input_vstreams_params, output_vstreams_params) as infer_pipeline:
    print("Starting inference...")
    # Try passing as LIST (common fix for single-input binding issues)
    results = infer_pipeline.infer([input_data])
    
    print("Inference finished. Keys:", results.keys())
    for name, data in results.items():
        print(f"Output: {name}")
        print(f"Shape: {data.shape}")
        # print(data.flatten()[:10])
