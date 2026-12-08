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
            username = input("\nUsername: ")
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


async def send_messages(writer):
    while not writer.is_closing():
        text = await asyncio.get_running_loop().run_in_executor(None, input, "")
        text = text.strip()
        if text:
            msg = {"type": "message", "content": text}
            await send_json(writer, msg)


async def receive_messages(reader, writer):
    connected = True
    while connected:
        data_dict = await read_json(reader)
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
    except ConnectionRefusedError:
        print("Server cannot be reached.")
        return
    print("Connected to server")

    if await login_menu(reader, writer):
        await asyncio.gather(send_messages(writer), receive_messages(reader, writer))

    await writer.wait_closed()


try:
    asyncio.run(tcp_client())
except KeyboardInterrupt:
    print("Goodbye")
