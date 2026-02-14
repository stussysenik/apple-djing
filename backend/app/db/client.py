from surrealdb import AsyncSurreal

from app.config import Settings
from app.db.schema import SCHEMA


class DatabaseManager:
    """Manages SurrealDB connection lifecycle."""

    def __init__(self):
        self._client: AsyncSurreal | None = None

    async def connect(self, settings: Settings):
        self._client = AsyncSurreal(settings.surreal_url)
        await self._client.connect()
        await self._client.signin({"username": settings.surreal_user, "password": settings.surreal_pass})
        await self._client.use(settings.surreal_ns, settings.surreal_db)

    async def disconnect(self):
        if self._client:
            await self._client.close()
            self._client = None

    async def init_schema(self):
        """Run schema definition queries."""
        for statement in SCHEMA:
            await self._client.query(statement)

    @property
    def client(self) -> AsyncSurreal:
        if not self._client:
            raise RuntimeError("Database not connected. Call connect() first.")
        return self._client

    async def query(self, sql: str, params: dict | None = None):
        if params:
            return await self._client.query(sql, params)
        return await self._client.query(sql)

    async def create(self, table: str, data: dict):
        return await self._client.create(table, data)

    async def select(self, thing: str):
        return await self._client.select(thing)

    async def update(self, thing: str, data: dict):
        return await self._client.merge(thing, data)

    async def delete(self, thing: str):
        return await self._client.delete(thing)


db_manager = DatabaseManager()
