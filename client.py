
import socket
import json
import struct
import os
import shlex

HOST = "127.0.0.1"
PORT = 9090


# отправка JSON-запроса
def send_json(sock, request):
    data = json.dumps(request).encode()
    sock.sendall(struct.pack("!I", len(data)) + data)


# получение JSON-ответа
def receive_json(sock):
    size = struct.unpack("!I", receive_data(sock, 4))[0]
    data = receive_data(sock, size)
    return json.loads(data.decode())


# получение указанного количества байтов
def receive_data(sock, size):
    data = b""

    while len(data) < size:
        part = sock.recv(size - len(data))

        if not part:
            raise ConnectionError("Соединение прервано")

        data += part

    return data


# отправка команды серверу
def send_request(request):
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as sock:
        sock.connect((HOST, PORT))
        send_json(sock, request)
        return receive_json(sock)


# основной цикл клиента
def main():
    print("FTP-клиент. Введите help для списка команд.")

    while True:
        try:
            command = shlex.split(input("myftp@shell$ "))

            if not command:
                continue

            action = command[0]

            if action == "help":
                print("ls")
                print("mkdir папка")
                print("rmdir папка")
                print("rm файл")
                print("rename старое_имя новое_имя")
                print("copy исходный_файл новый_файл")
                print("upload локальный_файл [имя_на_сервере]")
                print("download файл [локальное_имя]")
                print("exit")
                continue

            request = {"command": action}

            if action in ("mkdir", "rmdir", "rm"):
                request["name"] = command[1]

            elif action in ("rename", "copy"):
                request["name"] = command[1]
                request["new_name"] = command[2]

            elif action == "upload":
                local_path = command[1]
                server_name = command[2] if len(command) > 2 else os.path.basename(local_path)

                with open(local_path, "rb") as file:
                    content = file.read()

                request["name"] = server_name
                request["content"] = content.decode("latin1")

            elif action == "download":
                server_name = command[1]
                local_path = command[2] if len(command) > 2 else server_name

                request["name"] = server_name

            elif action not in ("ls", "exit"):
                print("Неизвестная команда. Введите help.")
                continue

            response = send_request(request)

            if response["status"] == "ok":
                if action == "download":
                    with open(local_path, "wb") as file:
                        file.write(response["content"].encode("latin1"))

                    print("Файл скачан:", local_path)

                elif action == "ls":
                    for item in response["result"]:
                        print(item)

                else:
                    print(response.get("result", "Готово"))

            else:
                print("Ошибка:", response["result"])

            if action == "exit":
                break

        except (IndexError, FileNotFoundError, ConnectionError, OSError, ValueError) as error:
            print("Ошибка:", error)


main()
