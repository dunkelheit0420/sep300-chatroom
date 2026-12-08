import asyncio
import json

from config import ENCODING, PORT, SERVER_HOST


async def tcp_client():
    try:
        reader, writer = await asyncio.open_connection(SERVER_HOST, PORT)
    except ConnectionRefusedError:
        print("Server cannot be reached.")
        return

    print("Connected to server")

    msg_dict = {"type": "message", "content": "hello"}
    msg_str = json.dumps(msg_dict) + "\n"
    msg_bytes = msg_str.encode(ENCODING)
    writer.write(msg_bytes)
    await writer.drain()
    reply_bytes = await reader.readline()
    if not reply_bytes:
        print("Server disconnected")
    else:
        reply_str = reply_bytes.decode(ENCODING)
        reply_dict = json.loads(reply_str)
        print(reply_dict)

    writer.close()
    await writer.wait_closed()


asyncio.run(tcp_client())
