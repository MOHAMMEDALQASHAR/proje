#!/bin/bash

# 🔄 تحديث نموذج العملات بعد التدريب على Colab

echo "🔄 Updating Currency Detection Model..."
echo ""

# التحقق من وجود النموذج الجديد
NEW_MODEL="currency_model_best.pt"

if [ ! -f "$NEW_MODEL" ]; then
    echo "❌ Error: New model '$NEW_MODEL' not found!"
    echo ""
    echo "Please download it from Colab first and place it in:"
    echo "   /home/mtm/Desktop/akilligoz/"
    echo ""
    echo "Steps:"
    echo "   1. Train on Colab"
    echo "   2. Download currency_model_best.pt"
    echo "   3. Transfer to Raspberry Pi:"
    echo "      scp currency_model_best.pt mtm@raspberry-ip:/home/mtm/Desktop/akilligoz/"
    exit 1
fi

echo "✅ Found new model: $NEW_MODEL"
echo ""

# نسخ احتياطية للنموذج القديم
OLD_MODEL="yolo_currency.pt"
BACKUP_DIR="model_backups"

if [ -f "$OLD_MODEL" ]; then
    echo "📦 Backing up old model..."
    mkdir -p "$BACKUP_DIR"
    timestamp=$(date +"%Y%m%d_%H%M%S")
    cp "$OLD_MODEL" "$BACKUP_DIR/yolo_currency_backup_$timestamp.pt"
    echo "   Backup saved to: $BACKUP_DIR/yolo_currency_backup_$timestamp.pt"
    echo ""
fi

# تحديث النموذج
echo "🔄 Updating model..."
cp "$NEW_MODEL" "$OLD_MODEL"

if [ $? -eq 0 ]; then
    echo "✅ Model updated successfully!"
    echo ""
    echo "📊 Model info:"
    ls -lh "$OLD_MODEL"
    echo ""
    echo "🚀 Next steps:"
    echo "   1. Restart your application: ./run.sh"
    echo "   2. Test currency detection"
    echo "   3. Verify accuracy with real banknotes"
    echo ""
    echo "💡 Tip: If the new model doesn't work well, restore from:"
    echo "   $BACKUP_DIR/"
else
    echo "❌ Error updating model!"
    exit 1
fi

echo "✅ Done!"
