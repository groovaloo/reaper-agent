"""Cliente Python de teste para a ponte groovaloo_bridge.lua.

Uso:
    python3 client.py ping
    python3 client.py track_count
    python3 client.py play_state
"""
import json
import os
import sys
import time
import uuid

BRIDGE_DIR = "/tmp/groovaloo_bridge"
CMD_PATH = os.path.join(BRIDGE_DIR, "command.json")
LOCK_PATH = CMD_PATH + ".lock"
RESP_PATH = os.path.join(BRIDGE_DIR, "response.json")

TIMEOUT_S = 5.0


def call(action: str, args: dict | None = None, timeout: float = TIMEOUT_S) -> dict:
    os.makedirs(BRIDGE_DIR, exist_ok=True)
    if os.path.exists(RESP_PATH):
        os.remove(RESP_PATH)

    call_id = str(uuid.uuid4())
    payload = {"id": call_id, "action": action, "args": args or {}}
    with open(CMD_PATH, "w") as f:
        json.dump(payload, f)
    # o lock só é criado depois do command.json estar completo, para o
    # script Lua nunca ler um ficheiro a meio de ser escrito
    open(LOCK_PATH, "w").close()

    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if os.path.exists(RESP_PATH):
            with open(RESP_PATH) as f:
                raw = f.read()
            try:
                data = json.loads(raw)
            except json.JSONDecodeError:
                time.sleep(0.05)
                continue
            if data.get("id") == call_id:
                return data
        time.sleep(0.05)

    raise TimeoutError(
        f"sem resposta da REAPER em {timeout}s — o script groovaloo_bridge.lua "
        "está a correr? (Actions -> Show action list -> Load ReaScript)"
    )


if __name__ == "__main__":
    action = sys.argv[1] if len(sys.argv) > 1 else "ping"
    print(call(action))
