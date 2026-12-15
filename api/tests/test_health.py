from httpx import ASGITransport, AsyncClient

from app.main import create_app


async def test_health_reports_api_and_db() -> None:
    transport = ASGITransport(app=create_app())
    async with AsyncClient(transport=transport, base_url='http://test') as client:
        res = await client.get('/api/health')

    assert res.status_code == 200
    assert res.json() == {'status': 'ok', 'db': 'ok'}
