"""Automated security clearance and resilience tests for Reset Path 2.0."""
import json
import time
import uuid
import pytest
from httpx import ASGITransport, AsyncClient
from jose import jwt
from sqlalchemy import delete

from backend.database.database import AsyncSessionLocal, engine, init_db
from backend.llm.model_router import LLMProviderError, ModelRouter
from backend.main import app
from backend.models.models import AnalysisReportV2, User
from backend.services.auth import ALGORITHM, SECRET_KEY


async def _register_user(client: AsyncClient, suffix: str):
    email = f"sec_{suffix}@example.com"
    res = await client.post("/auth/register", json={"email": email, "password": f"StrongPass!{suffix}"})
    assert res.status_code == 200
    body = res.json()
    return body["user"]["id"], body["access_token"]


@pytest.mark.asyncio
async def test_reject_invalid_expired_malformed_jwt():
    await init_db()
    expired = jwt.encode({"sub": "u1", "exp": int(time.time()) - 120}, SECRET_KEY, algorithm=ALGORITHM)
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            assert (await client.get("/auth/me")).status_code == 401
            for hdr in (
                {"Authorization": "Bearer not.a.jwt"},
                {"Authorization": "Basic dXNlcjpwYXNz"},
                {"Authorization": f"Bearer {expired}"},
            ):
                assert (await client.get("/auth/me", headers=hdr)).status_code == 401
                assert (await client.get("/api/v2/history", headers=hdr)).status_code == 401
    finally:
        await engine.dispose()


@pytest.mark.asyncio
async def test_cross_user_isolation_and_unauthenticated_rejection():
    await init_db()
    sfx = uuid.uuid4().hex[:8]
    uid_a = uid_b = rep_id = None
    try:
        async with AsyncClient(transport=ASGITransport(app=app), base_url="http://test") as client:
            uid_a, tok_a = await _register_user(client, f"a_{sfx}")
            uid_b, tok_b = await _register_user(client, f"b_{sfx}")
            hdr_a = {"Authorization": f"Bearer {tok_a}"}
            hdr_b = {"Authorization": f"Bearer {tok_b}"}

            rep_id = str(uuid.uuid4())
            async with AsyncSessionLocal() as db:
                db.add(
                    AnalysisReportV2(
                        id=rep_id,
                        user_id=uid_a,
                        github_username="octocat",
                        company_name="AcmeSec",
                        job_role="Backend Eng",
                        alignment_score=88.0,
                        verified_skills_count=4,
                        report_json=json.dumps(
                            {"id": rep_id, "company_name": "AcmeSec", "alignment": {"missing_skills": ["Go"]}}
                        ),
                        is_public=0,
                    )
                )
                await db.commit()

            # Unauthenticated rejected on private report
            assert (await client.get(f"/api/v2/reports/{rep_id}")).status_code == 401
            assert (await client.post(f"/api/v2/reports/{rep_id}/share")).status_code == 401
            assert (await client.delete(f"/api/v2/reports/{rep_id}")).status_code == 401
            assert (await client.get(f"/api/v2/reports/{rep_id}/export?format=pdf")).status_code == 401
            hist = (await client.get("/api/v2/history")).json()
            assert all(r["id"] != rep_id for r in hist)

            # User B rejected (403)
            assert (await client.get(f"/api/v2/reports/{rep_id}", headers=hdr_b)).status_code == 403
            assert (await client.post(f"/api/v2/reports/{rep_id}/share", headers=hdr_b)).status_code == 403
            assert (await client.delete(f"/api/v2/reports/{rep_id}", headers=hdr_b)).status_code == 403
            assert (await client.post("/api/v2/chat/project", headers=hdr_b, json={"question": "secret query", "user_id": uid_a})).status_code == 403
            assert (await client.post("/api/v2/chat/coach", headers=hdr_b, json={"message": "coach query", "report_id": rep_id})).status_code == 403

            # User A succeeds and cleans up
            assert (await client.get(f"/api/v2/reports/{rep_id}", headers=hdr_a)).status_code == 200
            sh = await client.post(f"/api/v2/reports/{rep_id}/share", headers=hdr_a)
            assert sh.status_code == 200
            assert (await client.get(f"/api/v2/reports/shared/{sh.json()['share_token']}")).status_code == 200
            assert (await client.delete(f"/api/v2/reports/{rep_id}", headers=hdr_a)).status_code == 200
            assert (await client.get(f"/api/v2/reports/{rep_id}", headers=hdr_a)).status_code == 404
    finally:
        async with AsyncSessionLocal() as db:
            if rep_id:
                await db.execute(delete(AnalysisReportV2).where(AnalysisReportV2.id == rep_id))
            user_ids = [u for u in (uid_a, uid_b) if u]
            if user_ids:
                await db.execute(delete(User).where(User.id.in_(user_ids)))
            await db.commit()
        await engine.dispose()


@pytest.mark.asyncio
async def test_model_router_handles_http_503_gracefully():
    router = ModelRouter()
    router.max_retries = 0
    router.gemini.api_key = "fake"
    router.groq.api_key = "fake"

    async def _fail_503(*args, **kwargs):
        raise RuntimeError("503 Service Unavailable")

    router.gemini.generate = _fail_503  # type: ignore
    router.groq.generate = _fail_503  # type: ignore

    with pytest.raises(LLMProviderError) as exc:
        await router.generate_text("hello", use_cache=False)
    assert "503" in str(exc.value)
