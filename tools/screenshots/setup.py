"""Fill a test Home Assistant with the demo house (demo.json): banner styles, popups, libraries, alerts, targets, dashboards.

Run with Home Assistant's Python (it has aiohttp): python setup.py [token file]. See README.md here.
"""

import asyncio
import json
import sys
from pathlib import Path

import aiohttp

HA = "http://localhost:8123"


async def main(token_file: str) -> None:
    token = json.loads(Path(token_file).read_text())["access_token"]
    cmds = json.loads((Path(__file__).parent / "demo.json").read_text())
    async with aiohttp.ClientSession() as s, s.ws_connect(f"{HA}/api/websocket") as ws:
        await ws.receive_json()
        await ws.send_json({"type": "auth", "access_token": token})
        await ws.receive_json()
        for i, c in enumerate(cmds, 1):
            await ws.send_json({"id": i, **c})
            while (r := await ws.receive_json()).get("id") != i:
                pass
            print(c["type"], c.get("name") or c.get("url_path") or "", "ok" if r["success"] else r.get("error"))


asyncio.run(main(sys.argv[1] if len(sys.argv) > 1 else "/tmp/eap-tok.json"))
