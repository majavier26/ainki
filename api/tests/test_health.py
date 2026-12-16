from httpx import AsyncClient


async def test_health_reports_api_and_db(client: AsyncClient) -> None:
    res = await client.get('/api/health')

    assert res.status_code == 200
    assert res.json() == {'status': 'ok', 'db': 'ok'}
