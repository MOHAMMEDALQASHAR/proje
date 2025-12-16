#!/bin/bash

# 📦 تحضير بيانات التدريب للرفع على Google Colab

echo "🚀 Preparing Turkish Lira dataset for Colab upload..."
echo ""

# التحقق من وجود المجلد
if [ ! -d "Turkish Lira" ]; then
    echo "❌ Error: 'Turkish Lira' folder not found!"
    echo "   Please make sure the folder exists in the current directory."
    exit 1
fi

# عد الصور
echo "📊 Counting images..."
total_images=$(find "Turkish Lira" -type f \( -name "*.jpg" -o -name "*.jpeg" -o -name "*.png" -o -name "*.PNG" -o -name "*.JPG" \) | wc -l)
echo "   Total images found: $total_images"
echo ""

# عرض التوزيع
echo "📁 Distribution:"
for currency in 5 10 20 50 100 200; do
    count=$(find "Turkish Lira/$currency" -type f \( -name "*.jpg" -o -name "*.jpeg" -o -name "*.png" -o -name "*.PNG" -o -name "*.JPG" \) 2>/dev/null | wc -l)
    echo "   $currency TL: $count images"
done
echo ""

# ضغط المجلد
echo "📦 Creating zip file..."
zip_file="Turkish_Lira_Dataset.zip"

# حذف الـ zip القديم إن وجد
if [ -f "$zip_file" ]; then
    rm "$zip_file"
fi

# إنشاء الـ zip الجديد
zip -r -q "$zip_file" "Turkish Lira" -x "*.txt" "*.DS_Store"

if [ $? -eq 0 ]; then
    echo "✅ Dataset compressed successfully!"
    echo ""
    echo "📦 Output file: $zip_file"
    size=$(du -h "$zip_file" | cut -f1)
    echo "   Size: $size"
    echo ""
    echo "📤 Next steps:"
    echo "   1. Download '$zip_file' to your computer"
    echo "   2. Upload it to Google Colab"
    echo "   3. In Colab, unzip with: !unzip Turkish_Lira_Dataset.zip"
    echo ""
    echo "   OR upload directly without zipping (slower but simpler)"
else
    echo "❌ Error creating zip file!"
    exit 1
fi

echo "✅ Done!"
