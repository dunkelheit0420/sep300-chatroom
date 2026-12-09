import asyncio
import json
import os
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
from getpass import getpass

from config import ENCODING, PORT, SERVER_HOST

RED = "\033[31m"
GREEN = "\033[32m"
YELLOW = "\033[33m"
CYAN = "\033[36m"
CYAN_BOLD = "\033[1;36m"
BOLD = "\033[1m"
UP_LINE = "\033[A"
CLEAR_LINE = "\033[K"
RESET = "\033[0m"

executor = ThreadPoolExecutor(max_workers=1)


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


def read_password(prompt):
    return getpass(prompt, echo_char="*")


async def ask(prompt, read=input):
    loop = asyncio.get_running_loop()
    return await loop.run_in_executor(executor, read, prompt)


async def login_menu(reader, writer):
    menu = {"1": "login", "2": "register"}

    connected = True
    user = None
    while connected and user is None:
        print(f"\n{BOLD}Menu:{RESET}\n1) Login\n2) Register")
        choice = await ask(f"{BOLD}Choose an option: {RESET}")
        if choice in menu:
            username = await ask(f"\n{BOLD}Username: {CYAN}")
            print(RESET, end="")
            username = username.strip()
            password = await ask(f"{BOLD}Password: {CYAN}", read_password)
            print(RESET, end="")

            msg_dict = {
                "type": menu[choice],
                "username": username,
                "password": password,
            }

            try:
                await send_json(writer, msg_dict)
                data_dict = await read_json(reader)
            except ConnectionError:
                data_dict = None

            if data_dict is None:
                print(f"{RED}Server disconnected.{RESET}")
                connected = False
            else:
                data_ok = data_dict.get("ok")
                data_info = data_dict.get("info", "")
                if data_ok:
                    print(f"{GREEN}{data_info}{RESET}")
                    user = username
                else:
                    print(f"{RED}{data_info}{RESET}")

        else:
            print(f"{RED}Invalid option. Try again.{RESET}")

    return user


async def send_messages(writer):
    while not writer.is_closing():
        text = await ask("")
        print(f"{UP_LINE}{CLEAR_LINE}", end="")
        text = text.strip()
        if text:
            msg_dict = {"type": "message", "content": text}
            try:
                await send_json(writer, msg_dict)
            except ConnectionError:
                writer.close()


async def receive_messages(reader, writer):
    connected = True
    last_sender = None
    while connected:
        try:
            data_dict = await read_json(reader)
        except ConnectionError:
            data_dict = None

        if data_dict is None:
            print(f"{RED}Server disconnected. Press Enter to exit.{RESET}")
            writer.close()
            connected = False
        else:
            type_data = data_dict.get("type", "")
            if type_data == "message":
                username = str(data_dict.get("username", "")).strip()
                if last_sender != username:
                    last_sender = username
                    sent_at = data_dict.get("sent_at", "")
                    dt = datetime.fromisoformat(sent_at)
                    dt_str = dt.strftime("%m/%d/%Y  %H:%M")
                    print(f"{CYAN_BOLD}{username}{RESET} [{dt_str} UTC]")
                content = data_dict.get("content", "")
                print(f"  {content}")
            elif type_data == "error":
                last_sender = None
                info = data_dict.get("info", "")
                print(f"{RED}Error: {info}{RESET}")
            elif type_data == "info":
                last_sender = None
                info = data_dict.get("info", "")
                print(f"{YELLOW}*** {info} ***{RESET}")


async def tcp_client():
    try:
        reader, writer = await asyncio.open_connection(SERVER_HOST, PORT)
    except OSError:
        print(f"{RED}Server cannot be reached.{RESET}")
        return
    print(f"{YELLOW}Connected to server.{RESET}")

    user = await login_menu(reader, writer)
    if user is not None:
        print(
            f"\n{YELLOW}Welcome {user}! Type a message and press Enter. "
            f"Ctrl+C to quit.{RESET}"
        )
        await asyncio.gather(send_messages(writer), receive_messages(reader, writer))
    writer.close()

    try:
        await writer.wait_closed()
    except ConnectionError:
        pass


try:
    asyncio.run(tcp_client())
except KeyboardInterrupt:
    print(f"\n{YELLOW}Goodbye!{RESET}")
    os._exit(0)
