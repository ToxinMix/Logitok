import customtkinter as ctk
import threading
from socket import socket, AF_INET, SOCK_STREAM

# ─── Глобальні змінні ────────────────────────────────────────
user_name = "Анонім"
root = None
login_window = None
chat_textbox = None
message_entry = None
sock = None


def add_message(text, sender=None):
    """Додає повідомлення в чат-поле"""
    chat_textbox.configure(state="normal")
    prefix = f"{sender}: " if sender else ""
    chat_textbox.insert("end", f"{prefix}{text}\n\n")
    chat_textbox.configure(state="disabled")
    chat_textbox.see("end")


def send_message():
    global user_name, sock
    text = message_entry.get().strip()
    if not text:
        return

    # Показуємо своє повідомлення одразу (optimistic UI)
    add_message(text, user_name)

    if sock:
        try:
            data = f"TEXT@{user_name}@{text}\n"
            sock.sendall(data.encode("utf-8"))
        except Exception as e:
            add_message(f"[Помилка відправки: {str(e)}]")
    else:
        add_message("[Ви не підключені до сервера]")

    message_entry.delete(0, "end")


def change_theme(new_theme):
    ctk.set_appearance_mode(new_theme)


def connect_to_server():
    global sock
    try:
        sock = socket(AF_INET, SOCK_STREAM)
        sock.connect(("localhost", 8080))           # ← тут можна змінити IP/порт
        hello = f"TEXT@{user_name}@[SYSTEM] {user_name} приєднався(лась) до чату!\n"
        sock.send(hello.encode("utf-8"))
        add_message("Ви підключились до чату!", "[Система]")
        threading.Thread(target=receive_messages, daemon=True).start()
    except Exception as e:
        add_message(f"Не вдалося підключитися до сервера: {str(e)}", "[Помилка]")


def receive_messages():
    global sock
    buffer = ""
    while True:
        try:
            chunk = sock.recv(4096)
            if not chunk:
                break
            buffer += chunk.decode("utf-8", errors="replace")

            while "\n" in buffer:
                line, buffer = buffer.split("\n", 1)
                line = line.strip()
                if not line:
                    continue

                parts = line.split("@", 2)
                if len(parts) < 2:
                    continue

                msg_type, author = parts[0], parts[1]

                if msg_type == "TEXT" and len(parts) == 3:
                    message = parts[2]
                    add_message(message, author)
                else:
                    add_message(line, "[Сервер]")

        except Exception as e:
            add_message(f"[Зв'язок з сервером втрачено: {str(e)}]", "[Помилка]")
            break

    if sock:
        sock.close()
        sock = None


# ─── Логін-вікно ─────────────────────────────────────────────
def create_login_window():
    global login_window

    login_window = ctk.CTkToplevel()
    login_window.title("Вхід у чат")
    login_window.geometry("400x260")
    login_window.resizable(False, False)
    login_window.attributes("-topmost", True)

    ctk.CTkLabel(
        login_window,
        text="Як тебе звати?",
        font=("Segoe UI", 18, "bold")
    ).pack(pady=(40, 20))

    entry_name = ctk.CTkEntry(
        login_window,
        placeholder_text="Твоє ім'я...",
        width=320,
        height=44,
        font=("Segoe UI", 14)
    )
    entry_name.pack(pady=10)
    entry_name.focus()

    def on_enter(event=None):
        open_chat(entry_name.get())

    entry_name.bind("<Return>", on_enter)

    ctk.CTkButton(
        login_window,
        text="Увійти в чат",
        width=320,
        height=44,
        font=("Segoe UI", 14, "bold"),
        command=on_enter
    ).pack(pady=30)


# ─── Головне вікно ───────────────────────────────────────────
def create_main_window():
    global root, chat_textbox, message_entry

    root = ctk.CTk()
    root.title("Чат")
    root.geometry("720x640")
    root.resizable(False, False)

    # Sidebar
    sidebar = ctk.CTkFrame(root, width=180, corner_radius=0)
    sidebar.pack(side="left", fill="y")

    ctk.CTkLabel(sidebar, text="Налаштування", font=("Segoe UI", 16, "bold")) \
        .pack(pady=(30, 20), padx=20)

    ctk.CTkLabel(sidebar, text="Тема:", font=("Segoe UI", 13)) \
        .pack(anchor="w", padx=30, pady=(10, 4))

    theme_var = ctk.StringVar(value="dark")

    ctk.CTkRadioButton(sidebar, text="Темна", value="dark", variable=theme_var,
                       command=lambda: change_theme("dark")) \
        .pack(anchor="w", padx=40, pady=4)

    ctk.CTkRadioButton(sidebar, text="Світла", value="light", variable=theme_var,
                       command=lambda: change_theme("light")) \
        .pack(anchor="w", padx=40, pady=4)

    ctk.CTkRadioButton(sidebar, text="Системна", value="system", variable=theme_var,
                       command=lambda: change_theme("system")) \
        .pack(anchor="w", padx=40, pady=4)

    # Основна область
    main_frame = ctk.CTkFrame(root)
    main_frame.pack(side="right", fill="both", expand=True, padx=10, pady=10)

    chat_textbox = ctk.CTkTextbox(
        main_frame,
        corner_radius=12,
        wrap="word",
        state="disabled",
        font=("Segoe UI", 13)
    )
    chat_textbox.pack(pady=(10, 10), fill="both", expand=True)

    bottom_frame = ctk.CTkFrame(main_frame, fg_color="transparent")
    bottom_frame.pack(fill="x", pady=(0, 10))

    message_entry = ctk.CTkEntry(
        bottom_frame,
        placeholder_text="Напиши повідомлення...",
        font=("Segoe UI", 14),
        height=44
    )
    message_entry.pack(side="left", fill="x", expand=True, padx=(0, 8))

    btn_send = ctk.CTkButton(
        bottom_frame,
        text="Надіслати",
        width=120,
        height=44,
        font=("Segoe UI", 14, "bold"),
        command=send_message
    )
    btn_send.pack(side="right")

    # Відправка по Enter
    def send_on_enter(event):
        send_message()
        return "break"

    message_entry.bind("<Return>", send_on_enter)


# ─── Логіка входу ────────────────────────────────────────────
def open_chat(username):
    global user_name, root, login_window
    user_name = username.strip() or "Анонім"

    login_window.destroy()
    root.deiconify()
    root.title(f"Чат — {user_name}")

    # Автоматичне підключення до сервера
    connect_to_server()


# ─── Запуск ──────────────────────────────────────────────────
if __name__ == "__main__":
    ctk.set_appearance_mode("dark")
    ctk.set_default_color_theme("dark-blue")

    create_main_window()
    root.withdraw()               # ховаємо головне вікно спочатку
    create_login_window()         # відкриваємо вікно логіну

    root.mainloop()