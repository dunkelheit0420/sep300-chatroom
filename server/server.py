import asyncio
import json

from config import ENCODING, HOST, PORT
from database import create_user, get_password_hash, init_db
from security import hash_password, verify_password


async def send_json(writer, data):
    data_str = json.dumps(data) + "\n"
    data_bytes = data_str.encode(ENCODING)
    writer.write(data_bytes)
    await writer.drain()


async def read_json(reader):
    data_bytes = await reader.readline()
    if not data_bytes:
        return None
    data_str = data_bytes.decode(ENCODING)
    data_dict = json.loads(data_str)
    return data_dict


async def send_auth(writer, ok, info):
    data_dict = {
        "type": "auth",
        "ok": ok,
        "info": info,
    }
    await send_json(writer, data_dict)


async def register(writer, username, password):
    if username.strip() == "" or password.strip() == "":
        await send_auth(writer, False, "Invalid username or password")
        return False
    pass_hash = hash_password(password)
    if create_user(username, pass_hash):
        await send_auth(writer, True, f"User {username} registered and logged in.")
        return True
    else:
        await send_auth(writer, False, "Username is already taken. Try again")
        return False


async def login(writer, username, password):
    pass_hash = get_password_hash(username)
    if pass_hash is not None and verify_password(password, pass_hash):
        await send_auth(writer, True, f"User {username} logged in.")
        return True
    else:
        await send_auth(writer, False, "Invalid username or password")
        return False


async def authenticate(reader, writer):
    username = None
    success = False
    while username is None:
        data_dict = await read_json(reader)
        if data_dict is None:
            return None

        if data_dict["type"] == "register":
            success = await register(
                writer, data_dict["username"], data_dict["password"]
            )
        elif data_dict["type"] == "login":
            success = await login(writer, data_dict["username"], data_dict["password"])
        else:
            await send_auth(writer, False, "Please log in first.")

        if success:
            username = data_dict["username"]

    return username


async def handle_client(reader, writer):
    username = await authenticate(reader, writer)
    if username is not None:
        print(f"{username} connected")

        data_dict = await read_json(reader)
        while data_dict is not None:
            await send_json(writer, data_dict)
            data_dict = await read_json(reader)

        print(f"{username} disconnected")

    writer.close()
    await writer.wait_closed()


async def main():
    init_db()
    server = await asyncio.start_server(handle_client, HOST, PORT)
    addr = server.sockets[0].getsockname()
    print(f"Server listening on port {addr[1]}")

    async with server:
        await server.serve_forever()


asyncio.run(main())
