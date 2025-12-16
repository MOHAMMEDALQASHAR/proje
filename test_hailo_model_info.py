import sys
sys.path.append('/usr/lib/python3/dist-packages')

import numpy as np
import os
from hailo_platform import HEF, VDevice, HailoStreamInterface, ConfigureParams, InputVStreamParams, OutputVStreamParams, FormatType

hef_path = "/usr/share/hailo-models/yolov8s_h8l.hef"

if not os.path.exists(hef_path):
    print(f"❌ HEF not found at {hef_path}")
    sys.exit(1)

print(f"✅ Loading HEF: {hef_path}")
hef = HEF(hef_path)

# Print Input/Output Info
print("\n--- Inputs ---")
for input_name in hef.get_input_vstream_infos():
    print(f"Name: {input_name.name}, Shape: {input_name.shape}, Format: {input_name.format}")

print("\n--- Outputs ---")
for output_name in hef.get_output_vstream_infos():
    print(f"Name: {output_name.name}, Shape: {output_name.shape}, Format: {output_name.format}")
