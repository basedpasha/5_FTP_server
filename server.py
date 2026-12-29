
import os
import socket
import json
import shutil
import struct
import threading

HOST = ""
PORT = 9090
BASE_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "server_files")

os.makedirs(BASE_DIR, exist_ok=True)  # создание рабочей папки


# получение указанного количества байтов
def receive_data(conn, size):
    data = b""

    while len(data) < size:
        part = conn.recv(size - len(data))

        if not part:
            raise ConnectionError("Соединение прервано")

        data += part

    return data


# получение JSON-запроса
def receive_json(conn):
    size = struct.unpack("!I", receive_data(conn, 4))[0]
    data = receive_data(conn, size)
    return json.loads(data.decode())


# отправка JSON-ответа
def send_json(conn, response):
    data = json.dumps(response).encode()
    conn.sendall(struct.pack("!I", len(data)) + data)


# проверка пути внутри рабочей папки
def get_path(name):
    path = os.path.abspath(os.path.join(BASE_DIR, name))

    if os.path.commonpath([BASE_DIR, path]) != BASE_DIR:
        raise ValueError("Доступ за пределы рабочей папки запрещен")

    return path


# обработка команд клиента
def process(request):
    command = request.get("command")
    name = request.get("name", "")

    try:
        if command == "ls":
            return {"status": "ok", "result": os.listdir(BASE_DIR)}

        elif command == "mkdir":
            os.mkdir(get_path(name))
            return {"status": "ok", "result": "Папка создана"}

        elif command == "rmdir":
            os.rmdir(get_path(name))
            return {"status": "ok", "result": "Папка удалена"}

        elif command == "rm":
            os.remove(get_path(name))
            return {"status": "ok", "result": "Файл удален"}

        elif command == "rename":
            old_path = get_path(name)
            new_path = get_path(request["new_name"])
            os.rename(old_path, new_path)
            return {"status": "ok", "result": "Файл переименован"}

        elif command == "copy":
            source = get_path(name)
            destination = get_path(request["new_name"])
            shutil.copy2(source, destination)
            return {"status": "ok", "result": "Файл скопирован"}

        elif command == "upload":
            path = get_path(name)
            content = request["content"].encode("latin1")

            with open(path, "wb") as file:
                file.write(content)

            return {"status": "ok", "result": "Файл загружен"}

        elif command == "download":
            path = get_path(name)

            with open(path, "rb") as file:
                content = file.read()

            return {
                "status": "ok",
                "content": content.decode("latin1")
            }

        elif command == "exit":
            return {"status": "ok", "result": "Отключение"}

        else:
            return {"status": "error", "result": "Неизвестная команда"}

    except Exception as error:
        return {"status": "error", "result": str(error)}


# обработка подключения клиента
def handle_client(conn, addr):
    print(f"Подключен клиент: {addr}")

    try:
        request = receive_json(conn)
        print(f"Команда: {request.get('command')}")

        response = process(request)
        send_json(conn, response)

    except Exception as error:
        print(f"Ошибка: {error}")

    finally:
        conn.close()
        print(f"Клиент отключен: {addr}")


# запуск сервера
def main():
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    sock.bind((HOST, PORT))
    sock.listen()

    print(f"Сервер запущен на порту {PORT}")

    while True:
        conn, addr = sock.accept()

        thread = threading.Thread(
            target=handle_client,
            args=(conn, addr)
        )
        thread.start()


main()
