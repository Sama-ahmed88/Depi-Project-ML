# Complaint Management Backend (Member 3)

FastAPI backend that receives complaints (text or audio), analyzes them,
routes them to the right department, and serves the dashboard.

## حالة الموديلات

| الجزء | الموديل | بيشتغل حقيقي لما |
|---|---|---|
| Department | LLM عن طريق Groq (`ml_models/department_llm.py`) | تحط `GROQ_API_KEY` في ملف `.env` |
| Sentiment | MARBERT (`ml_models/asr_sentiment.py`) | تحط فولدر `ml_models/sentiment_model` (شوف `ml_models/README.md`) |
| ASR | Whisper Large V3 عن طريق Groq (`ml_models/asr_service.py`) | نفس `GROQ_API_KEY` (مفيش موديل بيتحمّل على الجهاز) |
| Urgency | zero-shot mDeBERTa (`ml_models/urgency_zero_shot.py`) | تلقائي (`URGENCY_MODE=rule` يرجّع القاعدة القديمة) |
| RAG | bge-m3 + Groq (`ml_models/RAG.py`) | تعمل ملف الـ embeddings مرة واحدة (شوف `ml_models/README.md`) |

أي موديل مش جاهز بيشتغل مكانه موديل مزيف، فالسيرفر بيشتغل دايمًا.
علشان تعرف أنهي حقيقي وأنهي مزيف، افتح `http://127.0.0.1:8000/health`.

## تشغيل المشروع (Run)

```bash
cd backend
python -m venv venv
venv\Scripts\activate          # Windows   (Mac/Linux: source venv/bin/activate)
pip install -r requirements.txt
copy .env.example .env         # وبعدين افتح .env وحط الـ GROQ_API_KEY
uvicorn app.main:app --reload --reload-dir app
```

افتح: **http://127.0.0.1:8000/docs** هتلاقي كل الـ endpoints وتجربهم من المتصفح.

تشغيل التيستات:  `pytest -v`

## هيكل المشروع

```
app/
├── main.py              تشغيل السيرفر
├── database.py          الاتصال بالداتابيز (SQLite)
├── models.py            جداول الداتابيز
├── schemas.py           شكل الـ JSON + القيم المسموحة
├── routers/
│   ├── complaints.py    استقبال وعرض الشكاوى
│   └── dashboard.py     endpoints الداشبورد
└── services/
    ├── asr.py           ⬅ بينادي Whisper على Groq  (صوت → نص)
    ├── analyzer.py      ⬅ بينادي LLM الـ department و MARBERT الـ sentiment + قاعدة الـ urgency
    ├── rag.py           ⬅ مكان موديل Member 2  (رد مقترح)
    ├── routing.py       التوجيه الأوتوماتيكي (شغلك انت)
    └── pipeline.py      بيربط كل حاجة ببعض
ml_models/               كود زمايلك (من غير تعديل) + فولدر sentiment_model
tests/                   التيستات
```

## الاتفاق مع الفريق (Contract)

| الموديل | الدالة | بترجّع |
|---|---|---|
| ASR | `transcribe(audio_path: str)` | `str` النص |
| Department | `DepartmentClassifier.classify(text)` | `{"department", "needs_review", "reason", "evidence", "error", ...}` |
| Sentiment | `predict_sentiment(text)` | `{"label", "score", "model"}` |
| Urgency | `predict_urgency(text)` | `{"label": "low/medium/high/critical", "score"}` |
| RAG | `answer(query: str, department: str)` | `str` الرد |

القيم المسموحة:
- **department:** Access Management, Application Support, Hardware Support, Network Team, Security Team, Service Desk, Unknown
- **urgency:** low, medium, high, critical
- **sentiment:** positive, neutral, negative

## Endpoints

| Method | Path | الوظيفة |
|---|---|---|
| POST | `/complaints/text` | شكوى نص `{"text": "..."}` |
| POST | `/complaints/audio` | شكوى صوت (form-data, field `file`) — wav/mp3/m4a/ogg/webm/flac/mp4، أقصى حجم 25 MB |
| GET | `/complaints` | كل الشكاوى (فلتر `?department=&status=`) |
| GET | `/complaints/{id}` | شكوى واحدة |
| PATCH | `/complaints/{id}/status` | تغيير الحالة |
| GET | `/dashboard/urgent` | طابور العاجل |
| GET | `/dashboard/trends` | إحصائيات الأقسام |
| GET | `/dashboard/agents` | compliance scores |
| POST | `/rag/ask` | سؤال للـ RAG لوحده `{"question": "..."}` بيرجّع الحل + الحالات اللي اعتمد عليها |

## لو موديل وقع؟

لو الصوت نفسه بايظ أو مفيهوش كلام: الرد `422` ومفيش حاجة بتتحفظ، علشان المستخدم يسجّل تاني.

الشكوى مش بتضيع: بتتحفظ بحالة `failed` وتروح `Manual Review`، والسبب بيتكتب في `review_reason`.

الشكاوى اللي الـ department بتاعها `Unknown` بتروح `Manual Review` برضه.
وأرقام التليفونات والإيميلات بتتشال من النص (PII masking) قبل ما يتحفظ أو يروح لأي موديل.
