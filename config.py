import os

HOST = "0.0.0.0"
SERVER_HOST = os.environ.get("SERVER_HOST", "127.0.0.1")
PORT = 5555
ENCODING = "utf-8"
DB_PATH = "data/chat.db"