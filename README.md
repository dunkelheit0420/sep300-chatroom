# Terminal chatroom

A chatroom that runs in the terminal, built in Python with TCP sockets. People register or log in, and every message goes to everyone who is online.

![Two people chatting through the same server](docs/demo.svg)

**Built by** Daryl Gonzales (server and client) and a teammate (database and the first password module) for SEP300 at Seneca Polytechnic, December 2026.

## What it does

- Registers people and logs them in, and refuses wrong passwords and duplicate usernames
- Sends each message to everyone who is logged in, live
- Saves accounts and messages in SQLite
- Stores passwords only as salted hashes (Werkzeug)
- Runs the server and the client in separate Docker containers

## How it works

```mermaid
flowchart LR
  A[Client: daryl] <-->|JSON over TCP| S[asyncio server]
  B[Client: sam] <-->|JSON over TCP| S
  S <-->|accounts and messages| D[(SQLite)]
```

| File | What it does |
|---|---|
| `server/server.py` | Accepts connections, checks logins, broadcasts messages |
| `server/database.py` | Creates the tables, saves and reads accounts and messages |
| `server/security.py` | Hashes and checks passwords |
| `client/client.py` | Shows the menu, sends and receives at the same time |

## Run it

Build both images from the top folder:

```
docker build -t chat-server ./server
docker build -t chat-client ./client
```

Start the server:

```
docker run -p 5555:5555 -v chatdata:/app/data chat-server
```

Open one terminal per person and start a client:

```
docker run -it -e SERVER_HOST=host.docker.internal chat-client
```

Press Ctrl+C to leave. To clear all accounts and messages, run `docker container prune`, then `docker volume rm chatdata`.

## What I'd improve next

- Encrypt the connection with TLS, because messages and passwords travel as plain text for now
- Limit repeated login attempts and set a minimum password length
- Answer badly formed input with a clear error instead of dropping the connection
