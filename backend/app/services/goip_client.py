import httpx


class GoIPClient:
    async def fetch_sms(self, host: str, port: int, username: str, password: str) -> list[dict]:
        url = f"http://{host}:{port}/api/sms/inbox"
        async with httpx.AsyncClient(timeout=10.0) as client:
            resp = await client.get(url, auth=(username, password) if username else None)
            resp.raise_for_status()
            data = resp.json()
            return data if isinstance(data, list) else data.get("messages", [])
