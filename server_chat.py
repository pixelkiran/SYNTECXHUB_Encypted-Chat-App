import socket
import threading
import struct
import json
from Crypto.Cipher import AES
from Crypto.Random import get_random_bytes

# Shared AES-128 key
key = bytes.fromhex(input("Enter Secret Key: "))

if len(key) != 16:
    raise ValueError("Key must be 16 bytes!")

username = input("Enter Username: ")

def receive_data(sock, size):
    data = b""
    while len(data) < size:
        part = sock.recv(size - len(data))
        if not part:
            return None
        data += part
    return data

def encrypt_message(message):
    nonce = get_random_bytes(16)

    cipher = AES.new(key, AES.MODE_EAX, nonce=nonce)

    data = json.dumps({
        "user": username,
        "message": message
    }).encode()

    ciphertext, tag = cipher.encrypt_and_digest(data)

    return nonce + tag + ciphertext

def decrypt_message(data):
    nonce = data[:16]
    tag = data[16:32]
    ciphertext = data[32:]

    cipher = AES.new(key, AES.MODE_EAX, nonce=nonce)

    plaintext = cipher.decrypt_and_verify(ciphertext, tag)

    return json.loads(plaintext.decode())

def receive_messages():
    while True:
        try:
            header = receive_data(client, 4)
            if header is None:
                print("Server Disconnected!")
                break

            size = struct.unpack("!I", header)[0]

            if size < 33 or size > 1000000:
                break

            data = receive_data(client, size)
            if data is None:
                break

            msg = decrypt_message(data)

            print("\n" + msg["user"] + ": " + msg["message"])

        except Exception as e:
            print("Error:", e)
            break

client = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
client.connect(("127.0.0.1", 5555))

print("Connected to Secure Chat!")

threading.Thread(
    target=receive_messages,
    daemon=True
).start()

while True:
    message = input("Message: ")

    if message == "/quit":
        break

    encrypted = encrypt_message(message)

    packet = struct.pack("!I", len(encrypted)) + encrypted
    client.sendall(packet)

client.close()