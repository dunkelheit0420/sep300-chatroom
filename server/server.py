import asyncio
import json

from config import ENCODING, HOST, PORT


async def handle_client(reader, writer):
    print("New client connected")

    while True:
        data_bytes = await reader.readline()
        if not data_bytes:
            print("Client disconnected")
            break
        data_str = data_bytes.decode(ENCODING)
        data_dict = json.loads(data_str)
        print(data_dict)
        data = json.dumps(data_dict) + "\n"
        writer.write(data.encode(ENCODING))
        await writer.drain()

    writer.close()
    await writer.wait_closed()


async def main():
    server = await asyncio.start_server(handle_client, HOST, PORT)
    addr = server.sockets[0].getsockname()
    print(f"Server listening on port {addr[1]}")

    async with server:
        await server.serve_forever()


asyncio.run(main())
