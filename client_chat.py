import socket
import threading
import struct
from datetime import datetime
import base64

clients = []
lock = threading.Lock()

def receive_data(conn, size):
    data = b""
    while len(data) < size:
        part = conn.recv(size - len(data))
        if not part:
            return None
        data += part
    return data

def broadcast(message):
    packet = struct.pack("!I", len(message)) + message

    with lock:
        for client in clients[:]:
            try:
                client.sendall(packet)
            except OSError:
                clients.remove(client)
                client.close()

def handle_client(conn):
    try:
        while True:
            header = receive_data(conn, 4)
            if header is None:
                break

            size = struct.unpack("!I", header)[0]

            if size < 33 or size > 1000000:
                break

            message = receive_data(conn, size)
            if message is None:
                break

            # Save encrypted message
            with open("chat_log.txt", "a") as file:
                file.write(
                    datetime.now().isoformat() + " | " +
                    base64.b64encode(message).decode() + "\n"
                )

            broadcast(message)

    except OSError:
        pass

    finally:
        with lock:
            if conn in clients:
                clients.remove(conn)
        conn.close()

server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
server.bind(("127.0.0.1", 5555))
server.listen(10)

print("Secure Chat Server Started!")

while True:
    conn, addr = server.accept()
    print("Client Connected:", addr)

    with lock:
        clients.append(conn)

    threading.Thread(
        target=handle_client,
        args=(conn,),
        daemon=True
    ).start()