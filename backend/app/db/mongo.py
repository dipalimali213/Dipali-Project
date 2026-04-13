from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase
from pymongo.errors import PyMongoError

from app.core.config import get_settings


class MongoManager:
    def __init__(self) -> None:
        self.client: AsyncIOMotorClient | None = None
        self.database: AsyncIOMotorDatabase | None = None

    async def connect(self) -> None:
        settings = get_settings()
        try:
            self.client = AsyncIOMotorClient(settings.mongodb_uri, serverSelectionTimeoutMS=1500)
            await self.client.admin.command("ping")
            self.database = self.client[settings.mongodb_db_name]
        except PyMongoError:
            self.client = None
            self.database = None

    async def disconnect(self) -> None:
        if self.client is not None:
            self.client.close()


mongo_manager = MongoManager()
