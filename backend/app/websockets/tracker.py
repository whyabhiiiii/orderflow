import asyncio
import json
from fastapi import WebSocket, WebSocketDisconnect

from app.core.redis import redis_client


class ConnectionManager:
    def __init__(self):
        self.active: dict[int, list[WebSocket]] = {}

    async def connect(self, order_id: int, websocket: WebSocket):
        await websocket.accept()
        self.active.setdefault(order_id, []).append(websocket)

    def disconnect(self, order_id: int, websocket: WebSocket):
        connections = self.active.get(order_id, [])
        if websocket in connections:
            connections.remove(websocket)
        if not connections:
            self.active.pop(order_id, None)

    async def broadcast_to_order(self, order_id: int, message: dict):
        connections = self.active.get(order_id, [])
        dead = []
        for ws in connections:
            try:
                await ws.send_json(message)
            except Exception:
                dead.append(ws)
        for ws in dead:
            self.disconnect(order_id, ws)


manager = ConnectionManager()


async def listen_for_updates():
    pubsub = redis_client.pubsub()
    await pubsub.subscribe("order_updates", "driver_locations")

    async for message in pubsub.listen():
        if message["type"] != "message":
            continue

        channel = message["channel"]
        data = message["data"]

        if channel == "order_updates":
            order_id_str, status = data.split(":", 1)
            order_id = int(order_id_str)
            await manager.broadcast_to_order(order_id, {
                "type": "status_update",
                "order_id": order_id,
                "status": status,
            })

        elif channel == "driver_locations":
            # Ignore legacy events that lack an order ID.
            parts = data.split(":")
            if len(parts) != 4:
                continue
            try:
                order_id, driver_id = int(parts[0]), int(parts[1])
                lat, lng = float(parts[2]), float(parts[3])
            except ValueError:
                continue
            await manager.broadcast_to_order(order_id, {
                "type": "driver_location",
                "order_id": order_id,
                "driver_id": driver_id,
                "latitude": lat,
                "longitude": lng,
            })


async def websocket_endpoint(websocket: WebSocket, order_id: int):
    await manager.connect(order_id, websocket)
    try:
        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        manager.disconnect(order_id, websocket)
