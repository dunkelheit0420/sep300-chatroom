import asyncio
import json
import sqlite3

from config import ENCODING, HOST, PORT
from database import create_user, get_password_hash, init_db, save_message
from security import hash_password, verify_password

clients = set()


async def send_json(writer, data):
    data_str = json.dumps(data) + "\n"
    data_bytes = data_str.encode(ENCODING)
    writer.write(data_bytes)
    await writer.drain()


async def read_json(reader):
    data_bytes = await reader.readline()

    if not data_bytes:
        data = None
    else:
        data_str = data_bytes.decode(ENCODING)

        try:
            data = json.loads(data_str)
            if not isinstance(data, dict):
                data = {}
        except json.JSONDecodeError:
            data = {}

    return data


async def send_msg(writer, type_msg, ok, info):
    data_dict = {
        "type": type_msg,
        "ok": ok,
        "info": info,
    }

    await send_json(writer, data_dict)


async def register(writer, username, password):
    valid = False
    if username.strip() == "" or password.strip() == "":
        await send_msg(writer, "auth", False, "Username or password cannot be empty.")
    else:
        pass_hash = hash_password(password)

        try:
            if create_user(username, pass_hash):
                await send_msg(
                    writer, "auth", True, f"User {username} registered and logged in."
                )
                valid = True
            else:
                await send_msg(
                    writer, "auth", False, "Username is already taken. Try again"
                )
        except sqlite3.Error as error:
            print(f"Database error: {error}")
            await send_msg(writer, "error", False, "Server error, try again.")

    return valid


async def login(writer, username, password):
    valid = False
    try:
        pass_hash = get_password_hash(username)
        if pass_hash is not None and verify_password(password, pass_hash):
            await send_msg(writer, "auth", True, f"User {username} logged in.")
            valid = True
        else:
            await send_msg(writer, "auth", False, "Invalid username or password")
    except sqlite3.Error as error:
        print(f"Database error: {error}")
        await send_msg(writer, "error", False, "Server error, try again.")
        valid = False

    return valid


async def authenticate(reader, writer):
    username = None

    while username is None:
        data_dict = await read_json(reader)
        if data_dict is None:
            break

        type_data = data_dict.get("type", "").strip()
        user = data_dict.get("username", "").strip()
        password = data_dict.get("password", "")

        if type_data == "register":
            success = await register(writer, user, password)
        elif type_data == "login":
            success = await login(writer, user, password)
        else:
            await send_msg(writer, "auth", False, "Please log in first.")
            success = False

        if success:
            username = user

    return username


async def broadcast(data):
    for client in list(clients):
        try:
            await send_json(client, data)
        except ConnectionError:
            clients.discard(client)


async def handle_client(reader, writer):
    username = None
    try:
        username = await authenticate(reader, writer)
        if username is not None:
            print(f"{username} connected")

            clients.add(writer)
            data_dict = await read_json(reader)

            while data_dict is not None:
                type_data = data_dict.get("type", "").strip()
                content = data_dict.get("content", "").strip()
                if type_data == "message" and content:
                    try:
                        saved = save_message(username, content)
                        saved["type"] = "message"
                        await broadcast(saved)
                    except sqlite3.Error as error:
                        print(f"Database error: {error}")
                        await send_msg(
                            writer, "error", False, "Message could not be saved."
                        )
                else:
                    await send_msg(writer, "error", False, "Invalid message.")
                data_dict = await read_json(reader)
    except ConnectionError as error:
        print(f"Connection error: {error}")
    finally:
        clients.discard(writer)
        if username is None:
            username = "Client"
        print(f"{username} disconnected")
        writer.close()

    try:
        await writer.wait_closed()
    except ConnectionError as error:
        print(f"Connection error: {error}")


async def main():
    try:
        init_db()
    except sqlite3.Error as error:
        print(f"Server could not start, database error: {error}")
        return

    server = await asyncio.start_server(handle_client, HOST, PORT)
    addr = server.sockets[0].getsockname()
    print(f"Server listening on port {addr[1]}")

    async with server:
        await server.serve_forever()


try:
    asyncio.run(main())
except KeyboardInterrupt:
    print("Server stopped")
