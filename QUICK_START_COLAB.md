# ⚡ التدريب على Google Colab - دليل سريع

## 🎯 الخطوات بسرعة:

### الطريقة الأسهل (بدون ضغط):

1. **افتح Google Colab**: https://colab.research.google.com/

2. **ارفع الـ Notebook**:
   - File → Upload notebook
   - اختر `train_on_colab.ipynb` من جهازك

3. **فعّل GPU** (مهم جداً!):
   - Runtime → Change runtime type
   - Hardware accelerator → **GPU** (T4)
   - Save

4. **ارفع البيانات**:
   - اضغط على أيقونة الملفات 📁 على اليسار
   - قم بنسخ مجلد `Turkish Lira` من Raspberry Pi إلى جهازك أولاً:
     ```bash
     # على جهازك (ليس Raspberry Pi):
     scp -r mtm@raspberry-ip:/home/mtm/Desktop/akilligoz/"Turkish Lira" ~/Desktop/
     ```
   - ثم اسحب المجلد إلى Colab في موقع `/content/`

5. **ابدأ التدريب**:
   - Runtime → **Run all**
   - انتظر 20-30 دقيقة ☕

6. **حمّل النموذج**:
   - سيتم تحميل `currency_model_best.pt` تلقائياً
   - أو حمله يدوياً من قائمة الملفات

7. **انقل النموذج للـ Pi**:
   ```bash
   scp currency_model_best.pt mtm@raspberry-ip:/home/mtm/Desktop/akilligoz/
   ```

---

## 📊 المواصفات:
- ✅ **6000 صورة** (كل البيانات)
- ✅ **12 epochs** كما طلبت
- ✅ **YOLOv8s** (نموذج متوازن)
- ⚡ **20-30 دقيقة** على GPU
- 🎯 **دقة متوقعة**: 95%+

---

## ⚠️ نصيحة مهمة:
**لا تنسى تفعيل GPU!** وإلا سيأخذ ساعات!

---

## 📁 الملفات المتوفرة:
- `train_on_colab.ipynb` - Colab Notebook (استخدم هذا!)
- `COLAB_TRAINING_GUIDE.md` - الدليل الكامل المفصل
- `prepare_for_colab.sh` - لضغط البيانات (اختياري)

---

**🚀 بالتوفيق!**
