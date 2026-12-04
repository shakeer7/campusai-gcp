import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

from app.core.config import settings
from app.core.database import resolve_database_url
from app.models.user import User
from app.ai.vertex_client import run_vertex_orchestration
from app.ai.orchestrator import run_ai_orchestration
from app.ai.translator import translate_with_gcp, translate_text
from app.rag.embedder import generate_embedding
from app.services.storage_service import upload_document_to_gcs


def test_vertex_orchestration_fallback(db_session):
    u = db_session.query(User).filter(User.email == "rohan@test.ac.in").first()
    res = run_vertex_orchestration(
        user_message="What is my attendance?",
        conversation_history=[],
        current_user=u,
        db=db_session,
    )
    assert res["llm_provider"].startswith("vertexai")
    assert res["model"] == settings.VERTEX_MODEL_ID
    assert len(res["tools_executed"]) == 1
    assert res["tools_executed"][0]["tool_name"] == "get_my_attendance"


def test_unified_ai_orchestration_routes_to_vertex(db_session, monkeypatch):
    monkeypatch.setattr(settings, "LLM_PROVIDER", "vertexai")
    monkeypatch.setattr(settings, "GCP_MOCK_FALLBACK", True)
    u = db_session.query(User).filter(User.email == "rohan@test.ac.in").first()
    res = run_ai_orchestration(
        user_message="Show my timetable",
        conversation_history=[],
        current_user=u,
        db=db_session,
    )
    assert res["llm_provider"].startswith("vertexai")
    assert res["tools_executed"][0]["tool_name"] == "get_my_timetable"


def test_vertex_live_tool_calling_mocked(db_session, monkeypatch):
    monkeypatch.setattr(settings, "GCP_PROJECT_ID", "test-gcp-project")
    monkeypatch.setattr(settings, "GCP_MOCK_FALLBACK", False)

    # Mock google.genai & google.genai.types so test runs without requiring network or SDK package
    mock_types = MagicMock()
    mock_types.FunctionDeclaration.side_effect = lambda **kw: kw
    mock_types.Tool.side_effect = lambda **kw: kw
    mock_types.Content.side_effect = lambda **kw: kw
    mock_types.Part.from_text.side_effect = lambda **kw: kw
    mock_types.Part.from_function_response.side_effect = lambda **kw: kw
    mock_types.GenerateContentConfig.side_effect = lambda **kw: kw
    mock_types.AutomaticFunctionCallingConfig.side_effect = lambda **kw: kw

    fc = SimpleNamespace(name="get_my_attendance", args={})
    first_resp = SimpleNamespace(
        function_calls=[fc],
        candidates=[SimpleNamespace(content={"role": "model", "parts": []})],
        text=None,
    )
    second_resp = SimpleNamespace(
        function_calls=[],
        candidates=[SimpleNamespace(content={"role": "model", "parts": []})],
        text="Your attendance is 80.0% and you are eligible for exams.",
    )

    mock_models = MagicMock()
    mock_models.generate_content.side_effect = [first_resp, second_resp]
    mock_client = SimpleNamespace(models=mock_models)

    mock_genai = SimpleNamespace(Client=lambda **kw: mock_client, types=mock_types)
    mock_google = SimpleNamespace(genai=mock_genai)

    monkeypatch.setitem(sys.modules, "google", mock_google)
    monkeypatch.setitem(sys.modules, "google.genai", mock_genai)
    monkeypatch.setitem(sys.modules, "google.genai.types", mock_types)

    u = db_session.query(User).filter(User.email == "rohan@test.ac.in").first()
    res = run_vertex_orchestration(
        user_message="Check my attendance",
        conversation_history=[],
        current_user=u,
        db=db_session,
    )
    assert res["llm_provider"] == "vertexai"
    assert "80.0%" in res["message"]
    assert len(res["tools_executed"]) == 1
    assert res["tools_executed"][0]["tool_name"] == "get_my_attendance"
    assert res["tools_executed"][0]["status"] == "success"


def test_gcp_translate_helper(monkeypatch):
    monkeypatch.setattr(settings, "CLOUD_PROVIDER", "gcp")
    monkeypatch.setattr(settings, "GCP_MOCK_FALLBACK", True)
    translated, target, service = translate_text("आपकी उपस्थिति अच्छी है", target_lang="hi-Latn")
    assert target == "hi-Latn"
    assert service == "Google Cloud Translation"
    assert "Attendance" in translated

    t2, lang2 = translate_with_gcp("Hello CampusAI", target_lang="en", source_lang="en")
    assert t2 == "Hello CampusAI"
    assert lang2 == "en"


def test_gcs_upload_mock_and_live(monkeypatch):
    monkeypatch.setattr(settings, "GCP_MOCK_FALLBACK", True)
    assert upload_document_to_gcs(b"%PDF-1.4", "syllabus/test.pdf") is None

    monkeypatch.setattr(settings, "GCP_PROJECT_ID", "test-gcp-project")
    monkeypatch.setattr(settings, "GCS_BUCKET_DOCUMENTS", "campusai-test-bucket")
    monkeypatch.setattr(settings, "GCP_MOCK_FALLBACK", False)

    mock_blob = MagicMock()
    mock_bucket = MagicMock()
    mock_bucket.blob.return_value = mock_blob
    mock_storage_client = MagicMock()
    mock_storage_client.bucket.return_value = mock_bucket
    mock_storage_mod = SimpleNamespace(Client=lambda **kw: mock_storage_client)
    mock_google = SimpleNamespace(cloud=SimpleNamespace(storage=mock_storage_mod))

    monkeypatch.setitem(sys.modules, "google", mock_google)
    monkeypatch.setitem(sys.modules, "google.cloud", mock_google.cloud)
    monkeypatch.setitem(sys.modules, "google.cloud.storage", mock_storage_mod)

    uri = upload_document_to_gcs(b"%PDF-1.4", "syllabus/test.pdf")
    assert uri == "gs://campusai-test-bucket/syllabus/test.pdf"
    mock_blob.upload_from_string.assert_called_once()


def test_embedding_dimension_fallback():
    vec = generate_embedding("Cloud SQL pgvector and Vertex AI")
    assert len(vec) == 1024
    assert any(v != 0.0 for v in vec)


def test_cloud_sql_socket_resolution(monkeypatch):
    monkeypatch.setattr(settings, "CLOUD_SQL_CONNECTION_NAME", "my-proj:us-central1:campusai-pg")
    monkeypatch.setattr(settings, "DATABASE_URL", "sqlite:///./campusai.db")
    monkeypatch.setattr(settings, "POSTGRES_USER", "campusai_admin")
    monkeypatch.setattr(settings, "POSTGRES_PASSWORD", "secret123")
    monkeypatch.setattr(settings, "POSTGRES_DB", "campusai_db")

    url = resolve_database_url()
    assert url == "postgresql+psycopg://campusai_admin:secret123@/campusai_db?host=/cloudsql/my-proj:us-central1:campusai-pg"


from app.api.admin import get_system_stats
from app.api.chat import translate_message_endpoint, TranslateRequest
from app.api.voice import synthesize_speech_endpoint, SynthesizeRequest


def test_admin_stats_reports_gcp(db_session):
    admin_user = db_session.query(User).filter(User.email == "admin@test.ac.in").first()
    data = get_system_stats(admin=admin_user, db=db_session)
    assert data["cloud_provider"] == "GCP"
    assert data["database_storage"] == "Cloud SQL PostgreSQL with pgvector"


def test_translate_and_voice_endpoints_gcp_fallback(db_session):
    student_user = db_session.query(User).filter(User.email == "rohan@test.ac.in").first()
    tr = translate_message_endpoint(
        TranslateRequest(text="आपकी उपस्थिति अच्छी है", target_language="hi-Latn"),
        current_user=student_user,
    )
    assert tr.service == "Google Cloud Translation"
    assert "Attendance" in tr.translated_text

    tts = synthesize_speech_endpoint(
        SynthesizeRequest(text="Your attendance is 80 percent.", language="en"),
        current_user=student_user,
    )
    assert tts["provider"] == "browser_speech_synthesis_fallback"
