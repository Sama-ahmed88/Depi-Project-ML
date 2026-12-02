"""Run:  pytest -v     (runs with mock models: no API key or model files needed)"""
import os
import tempfile

# Use a throwaway database and force mock models for these tests
_tmp = tempfile.mkdtemp()
os.environ["DATABASE_URL"] = f"sqlite:///{_tmp}/test.db"
os.environ["UPLOAD_DIR"] = f"{_tmp}/uploads"
os.environ["GROQ_API_KEY"] = ""
os.environ["SENTIMENT_MODEL_DIR"] = f"{_tmp}/no_model_here"
os.environ["ASR_MODE"] = "mock"
os.environ["URGENCY_MODE"] = "rule"
os.environ["RAG_MODE"] = "mock"

from fastapi.testclient import TestClient  # noqa: E402

from app.main import app  # noqa: E402
from app.services import analyzer  # noqa: E402


def client():
    return TestClient(app)


def test_health_shows_models():
    with client() as c:
        body = c.get("/health").json()
        assert body["status"] == "ok"
        assert body["models"]["department"] == "mock"


def test_text_complaint_is_analyzed_and_routed():
    with client() as c:
        r = c.post("/complaints/text", json={"text": "النت فاصل من امبارح ومحدش بيرد عليا"})
        assert r.status_code == 201
        body = r.json()
        assert body["department"] == "Network Team"
        assert body["sentiment"] == "negative"
        assert body["urgency"] in {"low", "medium", "high", "critical"}
        assert body["assigned_queue"] == "Network Team"
        assert body["status"] == "routed"
        assert body["suggested_reply"]
        assert c.get(f"/complaints/{body['id']}").json()["id"] == body["id"]


def test_pii_is_masked_before_saving():
    with client() as c:
        body = c.post("/complaints/text", json={"text": "النت فاصل رقمي 01012345678 والايميل a@b.com"}).json()
        assert "01012345678" not in body["text"] and "PHONE_NUM" in body["text"]
        assert "EMAIL_ADDR" in body["text"]


def test_unknown_department_goes_to_manual_review():
    with client() as c:
        body = c.post("/complaints/text", json={"text": "ميعاد صرف المرتبات امتى"}).json()
        assert body["department"] == "Unknown"
        assert body["assigned_queue"] == "Manual Review"
        assert body["needs_human_review"] is True


def test_empty_text_rejected():
    with client() as c:
        assert c.post("/complaints/text", json={"text": "   "}).status_code == 422


def test_audio_complaint():
    with client() as c:
        r = c.post("/complaints/audio", files={"file": ("a.wav", b"fake-audio-bytes", "audio/wav")})
        assert r.status_code == 201
        assert r.json()["source"] == "audio"
        assert r.json()["text"]


def test_bad_audio_type_rejected():
    with client() as c:
        r = c.post("/complaints/audio", files={"file": ("a.txt", b"hello", "text/plain")})
        assert r.status_code == 415


def test_model_failure_does_not_lose_complaint(monkeypatch):
    def broken(_text):
        raise RuntimeError("model crashed")

    monkeypatch.setattr(analyzer, "analyze", broken)
    with client() as c:
        body = c.post("/complaints/text", json={"text": "any complaint here"}).json()
        assert body["status"] == "failed"
        assert body["assigned_queue"] == "Manual Review"
        assert "model crashed" in body["review_reason"]


def test_dashboard_endpoints():
    with client() as c:
        c.post("/complaints/text", json={"text": "النت مش شغال والشغل واقف عاجل"})
        assert c.get("/dashboard/urgent").json()[0]["priority_score"] >= 70
        assert c.get("/dashboard/trends").json()["total"] >= 1
        assert len(c.get("/dashboard/agents").json()) == 6
        assert c.get("/dashboard/forecast").status_code == 404     # forecasting was cancelled


def test_rag_ask_endpoint_mock():
    with client() as c:
        r = c.post("/rag/ask", json={"question": "الأوتلوك مش بيفتح"})
        assert r.status_code == 200
        assert r.json()["mode"] == "mock" and r.json()["answer"] and r.json()["cases"] == []
        assert c.post("/rag/ask", json={"question": ""}).status_code == 422


def test_audio_rejected_and_asr_down(monkeypatch):
    from app.services import asr

    def bad(path):
        raise asr.AudioRejected("no speech detected")

    def down(path):
        raise ConnectionError("Groq unreachable")

    with client() as c:
        monkeypatch.setattr(asr, "transcribe", bad)
        r = c.post("/complaints/audio", files={"file": ("a.wav", b"x", "audio/wav")})
        assert r.status_code == 422 and "no speech" in r.json()["detail"]

        monkeypatch.setattr(asr, "transcribe", down)
        r = c.post("/complaints/audio", files={"file": ("a.wav", b"x", "audio/wav")})
        assert r.status_code == 201 and r.json()["status"] == "failed"
        assert r.json()["assigned_queue"] == "Manual Review" and "Groq unreachable" in r.json()["review_reason"]


def test_rag_runs_in_parallel_with_analysis(monkeypatch):
    """Real RAG does not wait for the analysis: total time ~ max(analysis, rag), not the sum."""
    import time as _t

    from app.services import analyzer, rag

    real_analyze = analyzer.analyze

    def slow_analyze(text):
        _t.sleep(1.0)
        return real_analyze(text)

    def slow_rag(text, department=None):
        _t.sleep(1.0)
        return "حل مقترح"

    monkeypatch.setattr(analyzer, "analyze", slow_analyze)
    monkeypatch.setattr(rag, "is_real", lambda: True)
    monkeypatch.setattr(rag, "answer", slow_rag)
    with client() as c:
        start = _t.perf_counter()
        body = c.post("/complaints/text", json={"text": "النت فاصل من الصبح"}).json()
        took = _t.perf_counter() - start
    assert body["status"] == "routed" and body["suggested_reply"] == "حل مقترح"
    assert took < 1.8, f"took {took:.1f}s -> RAG did not run in parallel"
