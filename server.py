import json
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from typing import Dict

app = FastAPI()

class ConnectionManager:
    def __init__(self):
        # Mappa user_id -> WebSocket
        self.active_connections: Dict[str, WebSocket] = {}
        # Mappa user_id -> chiave_pubblica_pem
        self.public_keys: Dict[str, str] = {}

    async def connect(self, user_id: str, websocket: WebSocket):
        await websocket.accept()
        self.active_connections[user_id] = websocket
        print(f"[+] Connesso: {user_id}")

    def disconnect(self, user_id: str):
        if user_id in self.active_connections:
            del self.active_connections[user_id]
            print(f"[-] Disconnesso: {user_id}")

    async def send_to_user(self, recipient_id: str, payload: dict) -> bool:
        if recipient_id in self.active_connections:
            ws = self.active_connections[recipient_id]
            await ws.send_text(json.dumps(payload))
            return True
        return False

manager = ConnectionManager()

@app.websocket("/ws/{user_id}")
async def websocket_endpoint(websocket: WebSocket, user_id: str):
    await manager.connect(user_id, websocket)
    try:
        while True:
            raw_data = await websocket.receive_text()
            data = json.loads(raw_data)
            action = data.get("action")

            # Registrazione della chiave pubblica dell'utente
            if action == "register_key":
                manager.public_keys[user_id] = data.get("public_key")
                await websocket.send_text(json.dumps({"status": "key_registered"}))

            # Richiesta della chiave pubblica di un destinatario
            elif action == "get_key":
                target = data.get("target_id")
                target_key = manager.public_keys.get(target)
                await websocket.send_text(json.dumps({
                    "action": "key_response",
                    "target_id": target,
                    "public_key": target_key
                }))

            # Inoltro del messaggio cifrato
            elif action == "send_message":
                target = data.get("to")
                outbound = {
                    "action": "incoming_message",
                    "from": user_id,
                    "payload": data.get("payload")
                }
                delivered = await manager.send_to_user(target, outbound)
                if not delivered:
                    await websocket.send_text(json.dumps({
                        "status": "error",
                        "message": f"Utente '{target}' offline"
                    }))

    except WebSocketDisconnect:
        manager.disconnect(user_id)
    except Exception as e:
        print(f"Errore socket [{user_id}]: {e}")
        manager.disconnect(user_id)
