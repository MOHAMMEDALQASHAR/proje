try:
    import hailo_platform
    print("✅ hailo_platform found")
except ImportError:
    print("❌ hailo_platform NOT found")

try:
    from hailo_platform import HEF, VDevice, HailoStreamInterface, ConfigureParams, InputVStreamParams, OutputVStreamParams, FormatType
    print("✅ Classes imported")
except ImportError as e:
    print(f"❌ Classes import failed: {e}")
