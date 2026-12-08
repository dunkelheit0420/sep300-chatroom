import asyncio
import json
import os
from concurrent.futures import ThreadPoolExecutor
from getpass import getpass

from config import ENCODING, PORT, SERVER_HOST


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


async def login_menu(reader, writer):
    menu = {"1": "login", "2": "register"}

    logged_in = False
    connected = True
    while connected and not logged_in:
        choice = input("\nMenu:\n1) Login\n2) Register\nChoose an option: ")
        if choice in menu:
            username = input("\nUsername: ")
            password = getpass("Password: ", echo_char="*")
            data_dict = {
                "type": menu[choice],
                "username": username,
                "password": password,
            }
            try:
                await send_json(writer, data_dict)
                msg_dict = await read_json(reader)
            except OSError:
                msg_dict = None

            if msg_dict is None:
                print("Server disconnected.")
                connected = False
            else:
                print(msg_dict["info"])
                logged_in = msg_dict["ok"]

        else:
            print("Invalid option")

    return logged_in


async def send_messages(writer):
    while not writer.is_closing():
        executor = ThreadPoolExecutor(max_workers=1)
        text = await asyncio.get_running_loop().run_in_executor(executor, input, "")
        text = text.strip()
        if text:
            msg = {"type": "message", "content": text}
            try:
                await send_json(writer, msg)
            except ConnectionError:
                writer.close()


async def receive_messages(reader, writer):
    connected = True
    while connected:
        try:
            data_dict = await read_json(reader)
        except ConnectionError:
            data_dict = None

        if data_dict is None:
            print("Server disconnected. Press Enter to exit.")
            writer.close()
            connected = False
        else:
            type_data = data_dict.get("type", "").strip()
            if type_data == "message":
                user = data_dict.get("username", "").strip()
                content = data_dict.get("content", "")
                sent_at = data_dict.get("sent_at", "")
                print(f"[{sent_at}] {user}: {content}")
            elif type_data == "error":
                info = data_dict.get("info", "")
                print(f"Error: {info}")


async def tcp_client():
    try:
        reader, writer = await asyncio.open_connection(SERVER_HOST, PORT)
    except OSError:
        print("Server cannot be reached.")
        return
    print("Connected to server")

    if await login_menu(reader, writer):
        await asyncio.gather(send_messages(writer), receive_messages(reader, writer))

    writer.close()

    try:
        await writer.wait_closed()
    except ConnectionError as error:
        print(f"Connection error: {error}")


try:
    asyncio.run(tcp_client())
except KeyboardInterrupt:
    print("\nGoodbye")
    os._exit(0)
