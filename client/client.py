import asyncio
import json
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
        return None
    data_str = data_bytes.decode(ENCODING)
    data_dict = json.loads(data_str)
    return data_dict


async def login_menu(reader, writer):
    menu = {"1": "login", "2": "register"}

    logged_in = False
    connected = True
    while connected and not logged_in:
        choice = input("\nMenu:\n1) Login\n2) Register\nChoose an option: ")
        if choice in menu:
            username = input("Username: ")
            password = getpass("Password: ", echo_char="*")
            data_dict = {
                "type": menu[choice],
                "username": username,
                "password": password,
            }
            await send_json(writer, data_dict)
            msg_dict = await read_json(reader)
            if msg_dict is None:
                print("Server disconnected")
                connected = False
            else:
                print(msg_dict["info"])
                logged_in = msg_dict["ok"]
        else:
            print("Invalid option")

    return logged_in


async def tcp_client():
    try:
        reader, writer = await asyncio.open_connection(SERVER_HOST, PORT)
    except ConnectionRefusedError:
        print("Server cannot be reached.")
        return
    print("Connected to server")

    if await login_menu(reader, writer):
        msg_dict = {"type": "message", "content": "hello"}
        await send_json(writer, msg_dict)
        msg_dict = await read_json(reader)
        if msg_dict is not None:
            print(msg_dict)

    writer.close()
    await writer.wait_closed()


asyncio.run(tcp_client())
