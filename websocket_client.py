import asyncio
import json
import websockets


async def main():

    uri = "ws://127.0.0.1:8006/ws"
    async with websockets.connect(uri) as websocket:
        print("Connected to WebSocket Server")

        subscription = {
            "action": "subscribe",
         "resource_id": "INVALID-R99"        }

        await websocket.send(json.dumps(subscription))
        print("Subscription sent")

        while True:
            message = await websocket.recv()
            print("Received:", message)


if __name__ == "__main__":
    asyncio.run(main())