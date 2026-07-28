import asyncio
from app.services.telegram_admin_bot import start_admin_bot

if __name__ == "__main__":
    asyncio.run(start_admin_bot())