import asyncio
import json
import sys
import websockets
from crypto_utils import (
    genera_coppia_chiavi,
    serializza_chiave_pubblica,
    deserializza_chiave_pubblica,
    cifra_messaggio,
    decifra_messaggio
)

known_public_keys = {}

async def receive_handler(websocket, priv_key):
    """Gestisce la ricezione dei messaggi in background."""
    try:
        while True:
            response = await websocket.recv()
            data = json.loads(response)
            action = data.get("action")

            if action == "incoming_message":
                sender = data.get("from")
                payload = data.get("payload")
                try:
                    chiaro = decifra_messaggio(payload, priv_key)
                    print(f"\n[{sender}]: {chiaro}\n> ", end="")
                except Exception:
                    print(f"\n[!] Impossibile decifrare il messaggio da {sender}\n> ", end="")

            elif action == "key_response":
                target = data.get("target_id")
                pem = data.get("public_key")
                if pem:
                    known_public_keys[target] = deserializza_chiave_pubblica(pem)
                    print(f"\n[+] Chiave pubblica di '{target}' ricevuta.\n> ", end="")
                else:
                    print(f"\n[!] Utente '{target}' non trovato o non registrato.\n> ", end="")

    except websockets.exceptions.ConnectionClosed:
        print("\n[-] Connessione con il server interrotta.")

async def send_handler(websocket, user_id, priv_key):
    """Gestisce l'invio dei messaggi da terminale."""
    loop = asyncio.get_event_loop()
    while True:
        target_id = await loop.run_in_executor(None, input, "Destinatario: ")
        target_id = target_id.strip()
        
        if not target_id:
            continue

        # Se la chiave pubblica del destinatario non è memorizzata, la richiede al server
        if target_id not in known_public_keys:
            await websocket.send(json.dumps({
                "action": "get_key",
                "target_id": target_id
            }))
            await asyncio.sleep(1)

            if target_id not in known_public_keys:
                print("[!] Impossibile inviare il messaggio: chiave pubblica mancante.")
                continue

        testo = await loop.run_in_executor(None, input, f"Messaggio per {target_id}: ")
        if testo.strip():
            payload = cifra_messaggio(testo, known_public_keys[target_id])
            await websocket.send(json.dumps({
                "action": "send_message",
                "to": target_id,
                "payload": payload
            }))

async def main():
    if len(sys.argv) < 2:
        print("Uso correttot: python client.py <tuo_username>")
        return

    user_id = sys.argv[1]
    priv_key, pub_key = genera_coppia_chiavi()
    pub_pem = serializza_chiave_pubblica(pub_key)

    uri = f"ws://localhost:8000/ws/{user_id}"
    
    async with websockets.connect(uri) as websocket:
        print(f"[*] Connesso come '{user_id}'")
        
        # Registra la chiave pubblica sul server
        await websocket.send(json.dumps({
            "action": "register_key",
            "public_key": pub_pem
        }))

        # Avvia i task di invio e ricezione
        receive_task = asyncio.create_task(receive_handler(websocket, priv_key))
        send_task = asyncio.create_task(send_handler(websocket, user_id, priv_key))

        await asyncio.gather(receive_task, send_task)

if __name__ == "__main__":
    asyncio.run(main())