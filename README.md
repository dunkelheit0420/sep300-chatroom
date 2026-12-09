
# SEP300 Chatroom

Terminal chatroom with a client-server architecture. The server stores accounts (hashed passwords) and every message in SQLite and broadcasts messages to all logged-in users.

**Authors:** Daryl Gonzales, Shay Symonette

## Build

From the project's top folder:

```
docker build -t chat-server ./server
docker build -t chat-client ./client
```

## Run

Server:

```
docker run -p 5555:5555 -v chatdata:/app/data chat-server
```

Client (one terminal per user):

```
docker run -it -e SERVER_HOST=host.docker.internal chat-client
```

Log in or register from the menu, then type messages and press Enter. Ctrl+C exits.

## Reset the database

```
docker container prune
docker volume rm chatdata
```
