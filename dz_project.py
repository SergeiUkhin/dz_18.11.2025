import os
import shutil
from threading import Thread
from tkinter import Tk, messagebox, filedialog
from tkinter.ttk import Frame, Label, Entry, Button, Style
import tkinter as tk
import tkinter.font as tkfont

def choose_file(text_widget):
    file_path = filedialog.askopenfilename(title="Виберіть файл")
    if file_path:
        text_widget.delete(0, tk.END)
        text_widget.insert(0, file_path)

def choose_dir(text_widget_1, text_widget_2):
    directory = filedialog.askdirectory(title="Виберіть папку")
    if directory:
        # формуємо ім'я копії: папка/ copy_basename
        file_basename = os.path.basename(text_widget_1.get()) or "unnamed"
        dest_path = os.path.join(directory, f"copy_{file_basename}")
        text_widget_2.delete(0, tk.END)
        text_widget_2.insert(0, dest_path)

def _show_info(title, message):
    messagebox.showinfo(title, message)

def _show_error(title, message):
    messagebox.showerror(title, message)

def _set_widgets_state(state):
    """Увімкнути/вимкнути кнопки та поля (повинно викликатись з main thread)."""
    # Тут викликається тільки з main thread або через root.after
    entry1.configure(state=state)
    entry2.configure(state=state)
    btn1.configure(state=state)
    btn2.configure(state=state)
    btn3.configure(state=state)

def _update_status(text):
    """Оновити статус (повинен викликатись у main thread)."""
    status_label.config(text=text)

def _set_status_main(text):
    """Допоміжна: виклик оновлення статусу через root.after з фонового потоку."""
    root.after(0, lambda: _update_status(text))

def _set_widgets_state_main(state):
    """Допоміжна: увімк/вимкнути віджети з фонового потоку."""
    root.after(0, lambda: _set_widgets_state(state))

def _show_info_main(title, message):
    root.after(0, lambda: _show_info(title, message))

def _show_error_main(title, message):
    root.after(0, lambda: _show_error(title, message))

def _copy_worker(src, dst):
    """
    Фоновий потік: виконує копіювання і після закінчення викликає показ повідомлення
    у головному потоці через root.after.
    """
    try:
        # Перевірки вводу — викликаємо UI через root.after, щоб не торкатись UI з фонового потоку
        if not src or not dst:
            _show_error_main("Помилка", "Вкажіть обидва шляхи (джерело і призначення).")
            _set_widgets_state_main("normal")
            _set_status_main("Готово")
            return

        if not os.path.isfile(src):
            _show_error_main("Помилка", f"Файл джерела не знайдено:\n{src}")
            _set_widgets_state_main("normal")
            _set_status_main("Готово")
            return

        # Якщо користувач випадково ввів у dst шлях до папки, згенеруємо ім'я файлу
        if os.path.isdir(dst):
            basename = os.path.basename(src) or "unnamed"
            dst = os.path.join(dst, f"copy_{basename}")
        else:
            # якщо в dst вказана лише папка (без існування), а шлях закінчується сепаратором,
            # os.path.isdir(dst) може бути False — зробимо додаткову перевірку:
            if dst.endswith(os.path.sep) or dst.endswith("/"):
                basename = os.path.basename(src) or "unnamed"
                dst = os.path.join(dst, f"copy_{basename}")

        # Якщо dst — лише папка (наприклад користувач вставив шлях без filename), обробили, але
        # на всякий випадок переконаємось, що dirname існує.
        dst_dir = os.path.dirname(dst)
        if dst_dir and not os.path.exists(dst_dir):
            os.makedirs(dst_dir, exist_ok=True)

        # Захищене оновлення статусу в main thread
        _set_status_main("Копіювання...")

        # Копіювання; може кинути виключення, яке буде поймане нижче
        shutil.copy2(src, dst)

        # Після успіху показати діалог у головному потоці
        _show_info_main("Зкопійовано", f"Із: {src}\nВ: {dst}")
    except Exception as e:
        _show_error_main("Помилка під час копіювання", str(e))
    finally:
        # повернути стан віджетів і оновити статус в main thread
        _set_widgets_state_main("normal")
        _set_status_main("Готово")

def copy_file(source_file_path, copy_file_path):
    """
    Запускає копіювання в окремому потоці.
    Ця функція викликається від кнопки й виконує лише старт потоку.
    """
    # Заблокувати поля та кнопки в main thread
    _set_widgets_state("disabled")
    _update_status("Очікування...")
    # Старт фонового потоку
    worker = Thread(target=_copy_worker, args=(source_file_path, copy_file_path), daemon=True)
    worker.start()

# --------------------------------------------------------------------
# Вікно
root = Tk()
root.title("Копіювання файлів")
root.resizable(True, True)

# Рамка всередині вікна
frame = Frame(root, padding=12)
frame.pack(fill="both", expand=True)

# --------------------------------------------------------------------
# Шрифт
FONT = tkfont.Font(family="Segoe UI", size=12)
style = Style()
style.configure("TButton", font=FONT)
style.configure("TLabel", font=FONT)

# --------------------------------------------------------------------
# Підпис
label1 = Label(frame, text="Шлях до існуючого файлу:")
label1.grid(row=0, column=0, sticky="w", pady=(0, 6))

# Текстове поле 1
entry1 = Entry(frame, width=60, font=FONT)
entry1.grid(row=1, column=0, sticky="w", padx=(0, 6))

# Кнопка 1
btn1 = Button(frame, text="Вибрати Файл", command=lambda: choose_file(entry1))
btn1.grid(row=1, column=2, sticky="e")

# --------------------------------------------------------------------
# Підпис
label2 = Label(frame, text="Шлях до нового файлу:")
label2.grid(row=2, column=0, sticky="w", pady=(12, 6))

# Текстове поле 2
entry2 = Entry(frame, width=60, font=FONT)
entry2.grid(row=3, column=0, sticky="w", padx=(0, 6))

# Кнопка 2
btn2 = Button(frame, text="Вибрати Папку", command=lambda: choose_dir(entry1, entry2))
btn2.grid(row=3, column=2, sticky="e")

# --------------------------------------------------------------------
# Кнопка 3
btn3 = Button(frame, text="Копіювати", command=lambda: copy_file(entry1.get(), entry2.get()))
btn3.grid(row=4, column=0, sticky="w", pady=(24, 0))

# Статусна мітка
status_label = Label(frame, text="Готово", font=FONT)
status_label.grid(row=4, column=1, sticky="w", padx=(12,0))

# Налаштування розташування колонок (щоб кнопки не розтягувалися)
frame.grid_columnconfigure(0, weight=1)

# --------------------------------------------------------------------
root.mainloop()
