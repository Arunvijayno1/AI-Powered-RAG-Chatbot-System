"""
MongoDB connection management using Motor (async driver).
"""

from motor.motor_asyncio import AsyncIOMotorClient
from app.config import settings

client: AsyncIOMotorClient = None
db = None


async def connect_db():
    global client, db
    client = AsyncIOMotorClient(settings.MONGODB_URI)
    db = client[settings.MONGODB_DB_NAME]

    # Create indexes for performance
    await db.users.create_index("email", unique=True)
    await db.users.create_index("username", unique=True)
    await db.sessions.create_index([("user_id", 1), ("updated_at", -1)])
    await db.messages.create_index([("session_id", 1), ("created_at", 1)])
    await db.memories.create_index([("user_id", 1), ("created_at", -1)])
    await db.documents.create_index([("user_id", 1)])
    print("✅ Connected to MongoDB")


async def disconnect_db():
    global client
    if client:
        client.close()
        print("🔌 Disconnected from MongoDB")


def get_db():
    return db
