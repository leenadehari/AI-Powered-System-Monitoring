import asyncio
from fastapi import WebSocket


class ConnectionManager:
    def __init__(self):
        self.active: set[WebSocket] = set()

    async def connect(self, websocket: WebSocket) -> None:
        await websocket.accept()
        self.active.add(websocket)

    def disconnect(self, websocket: WebSocket) -> None:
        self.active.discard(websocket)

    async def broadcast(self, message: dict) -> None:
        async def send(client: WebSocket) -> None:
            try:
                await asyncio.wait_for(client.send_json(message), timeout=1.0)
            except Exception:
                self.disconnect(client)

        if self.active:
            await asyncio.gather(*(send(client) for client in tuple(self.active)), return_exceptions=True)
