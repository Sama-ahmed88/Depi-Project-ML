"""
Checks the teammates' real code is wired correctly, without internet:
  - department_llm.DepartmentClassifier with a fake LLM client (its own `client=` test hook)
  - asr_service.py (Groq Whisper) with a fake Groq client
Skipped automatically if the ML packages are not installed.
"""
import json
import types

import pytest

openai = pytest.importorskip("openai")
pytest.importorskip("faster_whisper")      # asr_sentiment.py (sentiment) imports it
pytest.importorskip("transformers")

from ml_models import asr_sentiment  # noqa: E402
from ml_models.department_llm import DepartmentClassifier  # noqa: E402


class FakeLLM:
    """Looks like openai.OpenAI: client.chat.completions.create(...) -> answer JSON."""

    def __init__(self, answer):
        msg = types.SimpleNamespace(content=json.dumps(answer))
        resp = types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])
        self.chat = types.SimpleNamespace(completions=types.SimpleNamespace(create=lambda **kw: resp))


def test_department_classifier_real_code():
    clf = DepartmentClassifier(client=FakeLLM(
        {"department": "Network Team", "evidence": "النت فاصل", "reason": "internet down"}), rpm=1000)
    r = clf.classify("النت فاصل من الصبح")
    assert r["department"] == "Network Team" and r["needs_review"] is False and r["evidence_found"] is True


def test_department_invented_label_is_blocked():
    clf = DepartmentClassifier(client=FakeLLM(
        {"department": "Billing", "evidence": "", "reason": "x"}), rpm=1000, max_retries=0)
    assert clf.classify("الفاتورة غلط")["department"] == "Unknown"


def test_analyzer_uses_llm_department(monkeypatch):
    from app.services import analyzer

    clf = DepartmentClassifier(client=FakeLLM(
        {"department": "Security Team", "evidence": "ايميل مشبوه", "reason": "phishing"}), rpm=1000)
    monkeypatch.setattr(analyzer, "_dept_clf", clf)
    res = analyzer.analyze("جالي ايميل مشبوه بيطلب الباسورد")
    assert res.department == "Security Team"
    assert res.urgency.value == "high"


def test_asr_service_real_code(tmp_path, monkeypatch):
    """asr_service.py as-is (Groq Whisper) with a fake Groq client - no internet."""
    pytest.importorskip("groq")
    from ml_models import asr_service

    sent = {}

    def fake_create(**kw):
        sent.update(kw)
        return types.SimpleNamespace(text="  الاوتلوك مش بيفتح  ")

    fake = types.SimpleNamespace(audio=types.SimpleNamespace(transcriptions=types.SimpleNamespace(create=fake_create)))
    monkeypatch.setattr(asr_service, "_get_client", lambda: fake)

    wav = tmp_path / "a.wav"
    wav.write_bytes(b"RIFF....")
    assert asr_service.transcribe_audio(str(wav)) == "الـ Outlook مش بيفتح"     # their IT-term normalisation
    assert sent["language"] == "ar" and sent["model"] == asr_service.DEFAULT_MODEL

    with pytest.raises(asr_service.InvalidAudioError):
        asr_service.transcribe_audio(str(tmp_path / "a.amr"))

    # backend wrapper: real path, empty transcript -> AudioRejected
    from app.services import asr
    monkeypatch.setattr(asr, "_real", asr_service)
    assert asr.transcribe(str(wav)) == "الـ Outlook مش بيفتح"
    fake.audio.transcriptions.create = lambda **kw: types.SimpleNamespace(text="   ")
    with pytest.raises(asr.AudioRejected):
        asr.transcribe(str(wav))


def test_rag_real_code(tmp_path, monkeypatch):
    """RAG.py as-is, with a fake embedding model and a fake Groq client (no downloads)."""
    import sys

    import numpy as np

    class FakeST:
        def __init__(self, name):
            pass

        def encode(self, texts, **kw):
            # "internet" texts -> [1,0], everything else -> [0,1]
            return np.array([[1.0, 0.0] if ("النت" in t or "net" in t) else [0.0, 1.0] for t in texts])

    monkeypatch.setitem(sys.modules, "sentence_transformers", types.SimpleNamespace(SentenceTransformer=FakeST))
    monkeypatch.setenv("GROQ_API_KEY", "test")
    sys.modules.pop("ml_models.RAG", None)
    from ml_models import RAG

    seen = {}

    def fake_create(**kw):
        seen["prompt"] = kw["messages"][1]["content"]
        msg = types.SimpleNamespace(content="Restart the router (Case #1, Row 0)")
        return types.SimpleNamespace(choices=[types.SimpleNamespace(message=msg)])

    monkeypatch.setattr(RAG, "client", types.SimpleNamespace(
        chat=types.SimpleNamespace(completions=types.SimpleNamespace(create=fake_create))))

    csv = tmp_path / "kb.csv"
    csv.write_text("description_raw,solution\nالنت فاصل,Restart the router\nالطابعة بايظة,Check the cable\n",
                   encoding="utf-8")
    records = RAG.load_csv_records(str(csv))
    emb = RAG.get_or_build_embeddings(records, cache_path=str(tmp_path / "emb.npy"))
    assert emb.shape[0] == 2 and (tmp_path / "emb.npy").exists()

    reply = RAG.answer_from_csv("النت مش شغال", records, emb)
    assert "router" in reply
    assert seen["prompt"].index("Restart the router") < seen["prompt"].index("Check the cable")  # best match first

    from app.services import rag
    monkeypatch.setattr(rag, "_rag", RAG)
    monkeypatch.setattr(rag, "_records", records)
    monkeypatch.setattr(rag, "_embeddings", emb)
    assert "router" in rag.answer("النت فاصل", "Network Team")
    out = rag.ask("النت فاصل")
    assert out["cases"][0]["solution"] == "Restart the router" and len(out["cases"]) == 2
    sys.modules.pop("ml_models.RAG", None)


def test_urgency_zero_shot_real_code(monkeypatch):
    """urgency_zero_shot.py with a fake zero-shot pipeline (no download)."""
    from ml_models import urgency_zero_shot

    calls = {}

    def fake_zs(text, candidate_labels, hypothesis_template):
        calls.update(labels=candidate_labels, template=hypothesis_template)
        return {"labels": ["critical", "high", "medium", "low"], "scores": [0.6, 0.2, 0.1, 0.1]}

    monkeypatch.setattr(urgency_zero_shot, "zs", fake_zs)
    assert urgency_zero_shot.predict_urgency("النت فاصل والشغل واقف") == {"label": "critical", "score": 0.6}
    assert calls["labels"] == ["low", "medium", "high", "critical"]
    assert calls["template"] == "The urgency of this support ticket is {}."

    from app.services import analyzer
    monkeypatch.setattr(analyzer, "_urg", urgency_zero_shot)
    assert analyzer.analyze("النت فاصل").urgency.value == "critical"


def _wav(path, samples):
    import wave

    import numpy as np
    with wave.open(str(path), "wb") as w:
        w.setnchannels(1); w.setsampwidth(2); w.setframerate(16000)
        w.writeframes(np.clip(samples, -32767, 32767).astype("<i2").tobytes())


def test_silent_recording_is_rejected(tmp_path, monkeypatch):
    """Silence / quiet room noise never reaches Groq; Whisper's invented phrases are rejected too."""
    import numpy as np

    from app.services import asr

    rng = np.random.default_rng(0)
    _wav(tmp_path / "silence.wav", np.zeros(16000 * 6))
    _wav(tmp_path / "room.wav", rng.normal(0, 30, 16000 * 6))                        # about -60 dB
    t = np.arange(16000 * 3) / 16000
    _wav(tmp_path / "voice.wav", np.sin(2 * np.pi * 220 * t) * 8000 * (np.sin(2 * np.pi * 3 * t) > 0))  # ~ -15 dB
    assert asr._is_silent(str(tmp_path / "silence.wav"))
    assert asr._is_silent(str(tmp_path / "room.wav"))
    assert not asr._is_silent(str(tmp_path / "voice.wav"))

    calls = []
    fake = types.SimpleNamespace(transcribe_audio=lambda p: calls.append(p) or "شكرا للمشاهدة.",
                                 InvalidAudioError=ValueError)
    monkeypatch.setattr(asr, "_real", fake)
    with pytest.raises(asr.AudioRejected, match="silent"):
        asr.transcribe(str(tmp_path / "silence.wav"))
    assert calls == []                                                                 # Groq not called
    with pytest.raises(asr.AudioRejected):
        asr.transcribe(str(tmp_path / "voice.wav"))                                     # invented phrase only
    fake.transcribe_audio = lambda p: "النت فاصل. شكرا للمشاهدة"
    assert asr.transcribe(str(tmp_path / "voice.wav")) == "النت فاصل. شكرا للمشاهدة"   # real speech kept
