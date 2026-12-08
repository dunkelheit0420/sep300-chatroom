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
        data_str = json.dumps(data_dict) + "\n"
        data_bytes = data_str.encode(ENCODING)
        writer.write(data_bytes)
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
