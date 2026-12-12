"""TCP proxy between the e2e API and Postgres, so a scenario can simulate a database outage (T-398d, TESTPLAN F3/F4)
without stopping the real cluster. Lives under tests/e2e only: nothing that ships uses it.

usage: db_proxy.py FLAG_FILE LISTEN_PORT UPSTREAM_HOST UPSTREAM_PORT
While FLAG_FILE exists the proxy drops every open connection and refuses (accepts, then closes at once) new ones, which the
client sees as a lost or refused connection. Remove the file and new connections go through again. Binds 127.0.0.1 only.
Migrations and the admin steps in scripts/e2e.sh connect to Postgres directly, not through here."""
import asyncio
import sys
from pathlib import Path

flag = Path(sys.argv[1])
listen_port, up_host, up_port = int(sys.argv[2]), sys.argv[3], int(sys.argv[4])
live: set[asyncio.StreamWriter] = set()


async def pipe(reader: asyncio.StreamReader, writer: asyncio.StreamWriter) -> None:
    try:
        while data := await reader.read(65536):
            writer.write(data)
            await writer.drain()
    except (ConnectionError, OSError):
        pass
    finally:
        writer.close()


async def handle(client_r: asyncio.StreamReader, client_w: asyncio.StreamWriter) -> None:
    if flag.exists():
        client_w.close()
        return
    try:
        up_r, up_w = await asyncio.wait_for(asyncio.open_connection(up_host, up_port), timeout=5)
    except (OSError, asyncio.TimeoutError):
        client_w.close()
        return
    live.update((client_w, up_w))
    try:
        await asyncio.gather(pipe(client_r, up_w), pipe(up_r, client_w))
    finally:
        live.discard(client_w)
        live.discard(up_w)
        client_w.close()
        up_w.close()


async def watch() -> None:
    while True:
        if flag.exists():
            for w in list(live):
                w.close()
        await asyncio.sleep(0.1)


async def main() -> None:
    server = await asyncio.start_server(handle, "127.0.0.1", listen_port)
    async with server:
        await asyncio.gather(server.serve_forever(), watch())

asyncio.run(main())
