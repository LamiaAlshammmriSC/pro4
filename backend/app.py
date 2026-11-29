import os
from flask import Flask, jsonify, request, send_from_directory
 
import db
from ai_model import SentimentModel
 
# ─────────────── التعديل (1): استيراد ───────────────
# قبل التعديل:
# from config import SERVER_PORT
# بعد التعديل:
from config import SERVER_PORT, DEBUG
# ─────────────────────────────────────────────────────────────────────
 
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
FRONTEND_DIR = os.path.abspath(os.path.join(BASE_DIR, "..", "frontend"))
 
if not os.path.isfile(os.path.join(FRONTEND_DIR, "index.html")):
    alt = os.path.join(BASE_DIR, "frontend")
    if os.path.isfile(os.path.join(alt, "index.html")):
        FRONTEND_DIR = alt
VALID_LABELS = {"positive", "negative", "neutral"}
 
app = Flask(__name__, static_folder=FRONTEND_DIR, static_url_path="")
model = SentimentModel()
 
 
def train_model():
 
    try:
        extra = db.get_training_examples()
    except Exception as e:
        print(f"  تعذر قراءة بيانات التدريب من MySQL: {e}")
        extra = []
    total = model.train(extra)
    print(f" تم تدريب النموذج على {total} مثال")   
    return total
 
 
# ─────────────── التعديل (4): إنشاء الجداول تلقائيًا ───────────────
# قبل التعديل:
#  ننشئ الجداول  من phpMyAdmin على جهازنا
#
# بعد التعديل: 
# ولازم يكون قبل التدريب، لأن train_model تقرأ من جدول training_data
try:
    db.init_db()
    print("DB ready")
except Exception as e:
    print(f"DB not ready: {e}")
# ─────────────────────────────────────────────────────────────────────
 
 
# ─────────────── التعديل (2): تدريب النموذج خارج الكتلة الرئيسية ───────────────
# قبل التعديل:    
# كان التدريب داخل  
# if __name__ == "__main__" 
# 
#
# بعد التعديل: فيتنفذ 
# (python app.py على جهازك، أو gunicorn app:app على الخادم)
_trained = train_model()
# ─────────────────────────────────────────────────────────────────────────────
 
 
@app.after_request
def add_cors(resp):
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    resp.headers["Access-Control-Allow-Methods"] = "GET, POST, DELETE, OPTIONS"
    return resp
 
 
@app.route("/")
def index():
    if not os.path.isfile(os.path.join(FRONTEND_DIR, "index.html")):
        return (
            f"<h2 dir='rtl'>ملف الواجهة غير موجود</h2>"
            f"<p dir='rtl'>تأكد أن مجلد <b>frontend</b> موجود بجانب مجلد backend.<br>"
            f"المسار المتوقع: <code>{FRONTEND_DIR}</code></p>",
            500,
        )
    return send_from_directory(FRONTEND_DIR, "index.html")
 
 
@app.route("/api/analyze", methods=["POST"])
def analyze():
    text = (request.get_json(silent=True) or {}).get("text", "").strip()
    if not text:
        return jsonify({"error": "الرجاء كتابة نص"}), 400
    if len(text) > 2000:
        return jsonify({"error": "النص طويل جدا (الحد 2000 حرف)"}), 400
 
    result = model.predict(text)
    try:
        result["id"] = db.save_analysis(text, result["sentiment"], result["confidence"])
    except Exception as e:
        return jsonify({"error": f"خطأ في قاعدة البيانات: {e}"}), 500
    return jsonify(result)
 
 
@app.route("/api/history")
def history():
    try:
        return jsonify(db.get_history())
    except Exception as e:
        return jsonify({"error": str(e)}), 500
 
 
@app.route("/api/history/<int:analysis_id>", methods=["DELETE"])
def delete(analysis_id):
    try:
        db.delete_analysis(analysis_id)
        return jsonify({"ok": True})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
 
 
@app.route("/api/stats")
def stats():
    try:
        return jsonify(db.get_stats())
    except Exception as e:
        return jsonify({"error": str(e)}), 500
 
 
@app.route("/api/feedback", methods=["POST"])
def feedback():
    data = request.get_json(silent=True) or {}
    text, label = data.get("text", "").strip(), data.get("label")
    if not text or label not in VALID_LABELS:
        return jsonify({"error": "بيانات غير صحيحة"}), 400
    try:
        db.add_training_example(text, label)
        total = train_model()
        return jsonify({"ok": True, "trained_on": total})
    except Exception as e:
        return jsonify({"error": str(e)}), 500
 
 
# ─────────────── التعديل (3): الكتلة الرئيسية ───────────────
# قبل التعديل:
# if __name__ == "__main__":
#     n = train_model()        
#     app.run(host="0.0.0.0", port=SERVER_PORT, debug=True)   
#
# بعد التعديل:
 
#   - debug=DEBUG  بدل True
#   - use_reloader=False

if __name__ == "__main__":
      
  app.run(host="0.0.0.0", port=SERVER_PORT, debug=DEBUG ,use_reloader=False) 
   
# ─────────────────────────────────────────────────────────────────────