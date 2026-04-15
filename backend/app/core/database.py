"""
CircuLytix v2 — MongoDB Database Connection
Async connection via Motor driver.
"""
from motor.motor_asyncio import AsyncIOMotorClient
from app.core.config import settings

# Global client and database references
client: AsyncIOMotorClient = None
database = None


async def connect_to_mongo():
    """Create MongoDB connection on application startup."""
    global client, database
    client = AsyncIOMotorClient(settings.MONGODB_URL)
    database = client[settings.MONGODB_DB_NAME]
    # Verify connection
    try:
        await client.admin.command("ping")
        print(f"[OK] Connected to MongoDB: {settings.MONGODB_DB_NAME}")
    except Exception as e:
        print(f"[WARN] MongoDB connection failed: {e}")
        print("  -> App will continue but database features will be unavailable")


async def close_mongo_connection():
    """Close MongoDB connection on application shutdown."""
    global client
    if client:
        client.close()
        print("[INFO] MongoDB connection closed")


def get_database():
    """Get the database instance."""
    return database


def get_collection(name: str):
    """Get a specific collection from the database."""
    if database is None:
        return None
    return database[name]
