# server.py
import socket
import threading
from datetime import datetime

HOST = '0.0.0.0'      # слухає на всіх інтерфейсах (локально і з мережі)
PORT = 8080
clients = {}          # словник: client_socket → username


def get_timestamp():
    return datetime.now().strftime("%H:%M:%S")


def broadcast(message, sender_socket=None):
    """Надсилає повідомлення всім клієнтам, крім відправника (опціонально)"""
    for client_socket in list(clients.keys()):
        if client_socket is sender_socket:
            continue
        try:
            client_socket.sendall(message.encode('utf-8'))
        except:
            # якщо клієнт від'єднався — видаляємо його
            remove_client(client_socket)


def remove_client(client_socket):
    if client_socket in clients:
        username = clients.pop(client_socket, "невідомий")
        print(f"[{get_timestamp()}] Клієнт вийшов: {username}")
        leave_msg = f"TEXT@SYSTEM@{username} вийшов з чату\n"
        broadcast(leave_msg)


def handle_client(client_socket, addr):
    print(f"[{get_timestamp()}] Нове підключення: {addr}")

    buffer = ""

    while True:
        try:
            data = client_socket.recv(4096)
            if not data:
                break

            buffer += data.decode('utf-8', errors='replace')

            while '\n' in buffer:
                line, buffer = buffer.split('\n', 1)
                line = line.strip()
                if not line:
                    continue

                parts = line.split('@', 2)
                if len(parts) < 2:
                    continue

                msg_type = parts[0]

                if msg_type == "TEXT":
                    if len(parts) == 3:
                        username = parts[1]
                        message = parts[2]

                        # запам'ятовуємо ім'я при першому повідомленні
                        if client_socket not in clients:
                            clients[client_socket] = username
                            print(f"[{get_timestamp()}] Зареєстровано: {username} ({addr})")
                            join_msg = f"TEXT@SYSTEM@{username} приєднався до чату\n"
                            broadcast(join_msg)

                        # розсилаємо повідомлення всім
                        full_msg = f"TEXT@{username}@{message}\n"
                        print(f"[{get_timestamp()}] {username}: {message}")
                        broadcast(full_msg, client_socket)

                    else:
                        print(f"[{get_timestamp()}] Некоректний TEXT формат: {line}")

                else:
                    print(f"[{get_timestamp()}] Невідомий тип повідомлення: {line}")

        except Exception as e:
            print(f"[{get_timestamp()}] Помилка з клієнтом {addr}: {e}")
            break

    # клієнт від'єднався
    remove_client(client_socket)
    client_socket.close()


def main():
    server = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    server.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    server.bind((HOST, PORT))
    server.listen(10)

    print(f"Сервер запущено → {HOST}:{PORT}")
    print("Очікування підключень...\n")

    while True:
        try:
            client_socket, addr = server.accept()
            thread = threading.Thread(
                target=handle_client,
                args=(client_socket, addr),
                daemon=True
            )
            thread.start()
        except KeyboardInterrupt:
            print("\nСервер зупинено")
            break
        except Exception as e:
            print(f"Помилка прийому підключення: {e}")

    server.close()


if __name__ == "__main__":
    main()