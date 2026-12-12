# -*- coding: utf-8 -*-
"""
ArchStruct 3D
Генератор структуры папок и превью-файлов для 3D-визуализатора.

Стек: customtkinter + Pillow.
"""

import os
import sys
import json
import subprocess
import tkinter as tk
from tkinter import filedialog

import customtkinter as ctk
from PIL import Image, ImageDraw, ImageFont


# ----------------------------------------------------------------------------
# Константы
# ----------------------------------------------------------------------------
APP_NAME = "ArchStruct 3D"
SETTINGS_FILE = "settings.json"

# Цвета акцентов и фона
COLOR_ACCENT = "#0EA5E9"       # сине-голубой акцент
COLOR_ACCENT_HOVER = "#0284C7"
COLOR_SUCCESS = "#22C55E"      # зелёный (успех)
COLOR_ERROR = "#EF4444"        # красный (ошибка)
COLOR_TEXT_MUTED = "#9CA3AF"

# Параметры превью-изображений
JPG_WIDTH = 1920
JPG_HEIGHT = 1080
JPG_BACKGROUND = (229, 231, 235)   # #E5E7EB
JPG_TEXT_COLOR = (55, 65, 81)      # тёмно-серый текст

ROOT_SUBFOLDERS = ["Photo", "3ds models", "ref", "visual"]


# ----------------------------------------------------------------------------
# Пути и настройки
# ----------------------------------------------------------------------------
def app_dir():
    """Каталог, рядом с которым лежит settings.json (скрипт или собранный exe)."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(sys.executable)
    return os.path.dirname(os.path.abspath(__file__))


def settings_path():
    return os.path.join(app_dir(), SETTINGS_FILE)


def default_desktop():
    """Рабочий стол пользователя (или домашний каталог как запасной вариант)."""
    desktop = os.path.join(os.path.expanduser("~"), "Desktop")
    if os.path.isdir(desktop):
        return desktop
    return os.path.expanduser("~")


def load_settings():
    path = settings_path()
    if os.path.isfile(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
                if isinstance(data, dict):
                    return data
        except (OSError, json.JSONDecodeError):
            return {}
    return {}


def save_settings(data):
    try:
        with open(settings_path(), "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
    except OSError:
        pass


# ----------------------------------------------------------------------------
# Генерация JPG-превью
# ----------------------------------------------------------------------------
def load_font(size):
    """Пытается загрузить системный TrueType-шрифт, иначе использует дефолтный."""
    candidates = ["segoeui.ttf", "arial.ttf", "calibri.ttf", "DejaVuSans.ttf"]
    windir = os.environ.get("WINDIR", r"C:\Windows")
    for name in candidates:
        candidate = os.path.join(windir, "Fonts", name)
        if os.path.isfile(candidate):
            try:
                return ImageFont.truetype(candidate, size)
            except OSError:
                continue
    for name in candidates:
        try:
            return ImageFont.truetype(name, size)
        except OSError:
            continue
    return ImageFont.load_default()


def generate_jpg(path, label):
    """Создаёт валидный .jpg 1920x1080 со светло-серым фоном и текстом по центру."""
    image = Image.new("RGB", (JPG_WIDTH, JPG_HEIGHT), JPG_BACKGROUND)
    draw = ImageDraw.Draw(image)
    font = load_font(120)

    bbox = draw.textbbox((0, 0), label, font=font)
    text_w = bbox[2] - bbox[0]
    text_h = bbox[3] - bbox[1]

    x = (JPG_WIDTH - text_w) / 2 - bbox[0]
    y = (JPG_HEIGHT - text_h) / 2 - bbox[1]

    draw.text((x, y), label, fill=JPG_TEXT_COLOR, font=font)
    image.save(path, "JPEG", quality=90)


# ----------------------------------------------------------------------------
# Приложение
# ----------------------------------------------------------------------------
class ArchStructApp(ctk.CTk):
    def __init__(self):
        ctk.set_appearance_mode("dark")
        ctk.set_default_color_theme("blue")
        super().__init__()

        self.settings = load_settings()
        self.project_path = None  # путь к последнему успешно созданному проекту

        self.title(APP_NAME)
        self.geometry("600x820")
        self.minsize(560, 760)

        self._build_ui()
        self.protocol("WM_DELETE_WINDOW", self._on_close)

    # ------------------------------------------------------------------ UI --
    def _build_ui(self):
        self.grid_columnconfigure(0, weight=1)
        self.grid_rowconfigure(0, weight=1)

        # Прокручиваемый контейнер (на случай маленьких экранов)
        container = ctk.CTkScrollableFrame(self, corner_radius=0, fg_color="transparent")
        container.grid(row=0, column=0, sticky="nsew", padx=0, pady=0)
        container.grid_columnconfigure(0, weight=1)

        pad = {"padx": 24, "pady": (0, 0)}

        # --- Заголовок ---
        header = ctk.CTkFrame(container, fg_color="transparent")
        header.grid(row=0, column=0, sticky="ew", padx=24, pady=(24, 8))
        header.grid_columnconfigure(0, weight=1)

        ctk.CTkLabel(
            header,
            text=APP_NAME,
            font=ctk.CTkFont(size=30, weight="bold"),
            text_color=COLOR_ACCENT,
        ).grid(row=0, column=0, sticky="w")

        ctk.CTkLabel(
            header,
            text="Генератор структуры 3D-проекта",
            font=ctk.CTkFont(size=14),
            text_color=COLOR_TEXT_MUTED,
        ).grid(row=1, column=0, sticky="w", pady=(2, 0))

        # --- Блок: Папка сохранения ---
        folder_card = self._card(container, "Папка сохранения")
        folder_card.grid(row=1, column=0, sticky="ew", padx=24, pady=(12, 0))
        folder_card.grid_columnconfigure(0, weight=1)

        path_row = ctk.CTkFrame(folder_card, fg_color="transparent")
        path_row.grid(row=1, column=0, sticky="ew", padx=16, pady=(4, 16))
        path_row.grid_columnconfigure(0, weight=1)

        self.path_var = tk.StringVar(value=self.settings.get("save_path") or default_desktop())
        self.path_entry = ctk.CTkEntry(
            path_row, textvariable=self.path_var, height=40, corner_radius=10
        )
        self.path_entry.grid(row=0, column=0, sticky="ew", padx=(0, 8))

        ctk.CTkButton(
            path_row,
            text="Обзор...",
            width=100,
            height=40,
            corner_radius=10,
            command=self.browse_folder,
        ).grid(row=0, column=1)

        # --- Блок: Название проекта ---
        name_card = self._card(container, "Название / номер проекта")
        name_card.grid(row=2, column=0, sticky="ew", padx=24, pady=(12, 0))
        name_card.grid_columnconfigure(0, weight=1)

        self.project_var = tk.StringVar(value=self.settings.get("project_name") or "Project_1")
        ctk.CTkEntry(
            name_card, textvariable=self.project_var, height=40, corner_radius=10
        ).grid(row=1, column=0, sticky="ew", padx=16, pady=(4, 16))

        # --- Блок: Базовые помещения ---
        base_card = self._card(container, "Базовые помещения")
        base_card.grid(row=3, column=0, sticky="ew", padx=24, pady=(12, 0))
        base_card.grid_columnconfigure((0, 1), weight=1)

        self.kitchen_var = tk.BooleanVar(value=True)
        self.hall_var = tk.BooleanVar(value=True)

        ctk.CTkCheckBox(
            base_card, text="Кухня-гостиная  (kitchen-gost)",
            variable=self.kitchen_var, corner_radius=6,
        ).grid(row=1, column=0, sticky="w", padx=16, pady=(4, 16))

        ctk.CTkCheckBox(
            base_card, text="Прихожая / Холл  (hall)",
            variable=self.hall_var, corner_radius=6,
        ).grid(row=1, column=1, sticky="w", padx=16, pady=(4, 16))

        # --- Блок: Комнаты и санузлы ---
        rooms_card = self._card(container, "Комнаты и санузлы")
        rooms_card.grid(row=4, column=0, sticky="ew", padx=24, pady=(12, 0))
        rooms_card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(rooms_card, text="Количество спален", anchor="w").grid(
            row=1, column=0, sticky="w", padx=16, pady=(4, 10)
        )
        self.bedroom_var = tk.StringVar(value="1")
        ctk.CTkSegmentedButton(
            rooms_card,
            values=["0", "1", "2", "3", "4", "5"],
            variable=self.bedroom_var,
        ).grid(row=1, column=1, sticky="e", padx=16, pady=(4, 10))

        ctk.CTkLabel(rooms_card, text="Количество санузлов", anchor="w").grid(
            row=2, column=0, sticky="w", padx=16, pady=(0, 10)
        )
        self.bathroom_var = tk.StringVar(value="1")
        ctk.CTkSegmentedButton(
            rooms_card,
            values=["0", "1", "2", "3", "4"],
            variable=self.bathroom_var,
        ).grid(row=2, column=1, sticky="e", padx=16, pady=(0, 10))

        ctk.CTkLabel(rooms_card, text="Дополнительные комнаты", anchor="w").grid(
            row=3, column=0, columnspan=2, sticky="w", padx=16, pady=(6, 4)
        )

        extras = ctk.CTkFrame(rooms_card, fg_color="transparent")
        extras.grid(row=4, column=0, columnspan=2, sticky="ew", padx=16, pady=(0, 16))

        self.detskaya_var = tk.BooleanVar(value=False)
        self.kabinet_var = tk.BooleanVar(value=False)
        self.garderob_var = tk.BooleanVar(value=False)

        ctk.CTkCheckBox(
            extras, text="Детская (detskaya)", variable=self.detskaya_var, corner_radius=6
        ).grid(row=0, column=0, sticky="w", padx=(0, 24), pady=4)
        ctk.CTkCheckBox(
            extras, text="Кабинет (kabinet)", variable=self.kabinet_var, corner_radius=6
        ).grid(row=0, column=1, sticky="w", padx=(0, 24), pady=4)
        ctk.CTkCheckBox(
            extras, text="Гардеробная (garderobnaya)", variable=self.garderob_var, corner_radius=6
        ).grid(row=0, column=2, sticky="w", pady=4)

        # --- Блок: Файлы ---
        files_card = self._card(container, "Настройка файлов")
        files_card.grid(row=5, column=0, sticky="ew", padx=24, pady=(12, 0))
        files_card.grid_columnconfigure(1, weight=1)

        ctk.CTkLabel(files_card, text="Количество JPG в каждой комнате", anchor="w").grid(
            row=1, column=0, sticky="w", padx=16, pady=(4, 16)
        )
        self.count_var = tk.StringVar(value="5")
        ctk.CTkEntry(
            files_card, textvariable=self.count_var, width=90, height=40, corner_radius=10
        ).grid(row=1, column=1, sticky="e", padx=16, pady=(4, 16))

        # --- Кнопка создания ---
        self.create_btn = ctk.CTkButton(
            container,
            text="Создать проект",
            height=52,
            corner_radius=12,
            font=ctk.CTkFont(size=17, weight="bold"),
            fg_color=COLOR_ACCENT,
            hover_color=COLOR_ACCENT_HOVER,
            command=self.create_project,
        )
        self.create_btn.grid(row=6, column=0, sticky="ew", padx=24, pady=(20, 8))

        # --- Статус-бар ---
        status_frame = ctk.CTkFrame(self, fg_color="transparent")
        status_frame.grid(row=1, column=0, sticky="ew", padx=24, pady=(8, 16))
        status_frame.grid_columnconfigure(0, weight=1)

        self.status_label = ctk.CTkLabel(
            status_frame,
            text="Готов к работе.",
            anchor="w",
            text_color=COLOR_TEXT_MUTED,
        )
        self.status_label.grid(row=0, column=0, sticky="ew")

        self.open_btn = ctk.CTkButton(
            status_frame,
            text="Открыть папку проекта",
            width=180,
            height=36,
            corner_radius=10,
            state="disabled",
            command=self.open_project_folder,
        )
        self.open_btn.grid(row=0, column=1, padx=(12, 0))

    def _card(self, parent, title):
        """Создаёт карточку-секцию с заголовком и возвращает её фрейм."""
        card = ctk.CTkFrame(parent, corner_radius=14)
        card.grid_columnconfigure(0, weight=1)
        ctk.CTkLabel(
            card,
            text=title,
            font=ctk.CTkFont(size=14, weight="bold"),
            text_color=COLOR_ACCENT,
            anchor="w",
        ).grid(row=0, column=0, sticky="w", padx=16, pady=(14, 6))
        return card

    # ------------------------------------------------------------- Логика ---
    def browse_folder(self):
        initial = self.path_var.get().strip() or default_desktop()
        chosen = filedialog.askdirectory(
            initialdir=initial, title="Выберите папку сохранения"
        )
        if chosen:
            chosen = os.path.normpath(chosen)
            self.path_var.set(chosen)
            self.settings["save_path"] = chosen
            save_settings(self.settings)
            self.set_status("Папка сохранения обновлена.", error=False)

    def collect_rooms(self):
        """Формирует список имён папок помещений на основе выбора пользователя."""
        rooms = []

        if self.kitchen_var.get():
            rooms.append("kitchen-gost")
        if self.hall_var.get():
            rooms.append("hall")

        bedrooms = int(self.bedroom_var.get())
        if bedrooms == 1:
            rooms.append("spalna")
        elif bedrooms > 1:
            for i in range(1, bedrooms + 1):
                rooms.append("spalna_{}".format(i))

        bathrooms = int(self.bathroom_var.get())
        if bathrooms == 1:
            rooms.append("SU")
        elif bathrooms > 1:
            for i in range(1, bathrooms + 1):
                rooms.append("SU_{}".format(i))

        if self.detskaya_var.get():
            rooms.append("detskaya")
        if self.kabinet_var.get():
            rooms.append("kabinet")
        if self.garderob_var.get():
            rooms.append("garderobnaya")

        return rooms

    def create_project(self):
        base_path = self.path_var.get().strip()
        project_name = self.project_var.get().strip()

        # --- Валидация ---
        if not base_path:
            self.set_status("Укажите папку сохранения.", error=True)
            return
        if not os.path.isdir(base_path):
            self.set_status("Указанная папка сохранения не существует.", error=True)
            return
        if not project_name:
            self.set_status("Введите название / номер проекта.", error=True)
            return

        # Защита от недопустимых символов в имени папки
        invalid = set('\\/:*?"<>|')
        if any(ch in invalid for ch in project_name):
            self.set_status("Название проекта содержит недопустимые символы.", error=True)
            return

        count_raw = self.count_var.get().strip()
        try:
            jpg_count = int(count_raw)
            if jpg_count < 1:
                raise ValueError
        except ValueError:
            self.set_status("Некорректное количество JPG (введите целое число ≥ 1).", error=True)
            return

        project_dir = os.path.join(base_path, project_name)

        if os.path.exists(project_dir):
            self.set_status(
                "Папка проекта уже существует — файлы не перезаписывались.", error=True
            )
            return

        self.create_btn.configure(state="disabled")
        self.update_idletasks()

        try:
            os.makedirs(project_dir)

            for sub in ROOT_SUBFOLDERS:
                os.makedirs(os.path.join(project_dir, sub))

            rooms = self.collect_rooms()
            visual_dir = os.path.join(project_dir, "visual")

            for room in rooms:
                room_dir = os.path.join(visual_dir, room)
                os.makedirs(room_dir, exist_ok=True)

                # Имя файла: Заглавная первая буква + _ + трёхзначный номер
                prefix = room[0].upper() + room[1:]
                for i in range(1, jpg_count + 1):
                    filename = "{}_{:03d}.jpg".format(prefix, i)
                    generate_jpg(
                        os.path.join(room_dir, filename),
                        "{}_{:03d}".format(prefix, i),
                    )

        except OSError as exc:
            self.create_btn.configure(state="normal")
            self.set_status("Ошибка при создании: {}".format(exc), error=True)
            return
        except Exception as exc:  # noqa: BLE001 - защита от неожиданных ошибок Pillow
            self.create_btn.configure(state="normal")
            self.set_status("Непредвиденная ошибка: {}".format(exc), error=True)
            return

        self.create_btn.configure(state="normal")
        self.project_path = project_dir
        self.open_btn.configure(state="normal")

        # Сохраняем настройки
        self.settings["save_path"] = base_path
        self.settings["project_name"] = project_name
        save_settings(self.settings)

        self.set_status("Проект успешно создан: {}".format(project_dir), error=False)

    def open_project_folder(self):
        if not self.project_path or not os.path.isdir(self.project_path):
            self.set_status("Папка проекта не найдена.", error=True)
            return
        try:
            os.startfile(self.project_path)  # noqa: S606 - Windows-специфично
        except AttributeError:
            # Запасной вариант для не-Windows систем
            try:
                subprocess.Popen(["explorer", os.path.normpath(self.project_path)])
            except OSError as exc:
                self.set_status("Не удалось открыть папку: {}".format(exc), error=True)

    def set_status(self, message, error=False):
        self.status_label.configure(
            text=message,
            text_color=COLOR_ERROR if error else COLOR_SUCCESS,
        )

    def _on_close(self):
        # На всякий случай фиксируем путь и имя проекта при выходе
        path = self.path_var.get().strip()
        if path:
            self.settings["save_path"] = path
        self.settings["project_name"] = self.project_var.get().strip()
        save_settings(self.settings)
        self.destroy()


def main():
    app = ArchStructApp()
    app.mainloop()


if __name__ == "__main__":
    main()
