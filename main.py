"""Окно лаунчера Lumen."""
import os
import queue
import subprocess
import sys
import threading

import customtkinter as ctk

import core

BG, SIDE, CARD, FIELD = "#0e0e13", "#14141b", "#191922", "#22222d"
TEXT, MUTED = "#f4f4f7", "#8b8b99"
ACCENTS = {"Фиолетовый": "#7c6cff", "Бирюзовый": "#16b8a6", "Розовый": "#ec5c9c", "Синий": "#3b82f6"}
DEFAULTS = {"ram": 4, "width": 1280, "height": 720, "fullscreen": False, "jvm": "", "server": "",
            "client_id": "", "nick": "", "nicks": [], "accounts": [], "account": None,
            "hide": True, "accent": "Фиолетовый"}


def font(size, weight="normal"):
    return ctk.CTkFont("Segoe UI", size, weight)


class App(ctk.CTk):
    def __init__(self):
        ctk.set_appearance_mode("dark")
        super().__init__(fg_color=BG)
        self.title("Lumen Launcher")
        self.geometry("860x540")
        self.resizable(False, False)
        self.events = queue.Queue()
        self.busy = False
        self.status_text = "Готово к запуску"
        self.settings = {**DEFAULTS, **core.load_settings()}
        self.page = "Играть"
        self.build()
        self.protocol("WM_DELETE_WINDOW", self.close)
        self.after(100, self.poll)

    # ---------- каркас ----------
    @property
    def accent(self):
        return ACCENTS.get(self.settings["accent"], ACCENTS["Фиолетовый"])

    def build(self):
        for child in self.winfo_children():
            child.destroy()
        side = ctk.CTkFrame(self, width=200, corner_radius=0, fg_color=SIDE)
        side.pack(side="left", fill="y")
        side.pack_propagate(False)
        ctk.CTkLabel(side, text="LUMEN", font=font(26, "bold"), text_color=self.accent).pack(pady=(30, 0))
        ctk.CTkLabel(side, text="visual client", font=font(12), text_color=MUTED).pack(pady=(0, 30))
        for name in ("Играть", "Аккаунты", "Настройки"):
            active = name == self.page
            ctk.CTkButton(side, text=name, anchor="w", height=40, corner_radius=10, font=font(14),
                          fg_color=self.accent if active else "transparent", hover_color=FIELD,
                          text_color=TEXT, command=lambda n=name: self.show(n)).pack(fill="x", padx=14, pady=3)
        ctk.CTkLabel(side, text=f"Minecraft {core.MC}", font=font(11), text_color=MUTED).pack(side="bottom", pady=16)

        self.body = ctk.CTkFrame(self, fg_color=BG)
        self.body.pack(side="left", fill="both", expand=True, padx=26, pady=22)
        {"Играть": self.page_play, "Аккаунты": self.page_accounts, "Настройки": self.page_settings}[self.page]()

    def show(self, page):
        self.save()
        self.page = page
        self.build()

    def card(self, parent=None, title=None):
        frame = ctk.CTkFrame(parent or self.body, fg_color=CARD, corner_radius=14)
        frame.pack(fill="x", pady=(0, 12))
        if title:
            ctk.CTkLabel(frame, text=title, font=font(13, "bold")).pack(anchor="w", padx=16, pady=(10, 4))
        return frame

    def heading(self, text):
        ctk.CTkLabel(self.body, text=text, font=font(24, "bold")).pack(anchor="w", pady=(0, 14))

    def button(self, parent, text, command, primary=True, **kw):
        options = dict(corner_radius=10, font=font(13), text_color=TEXT,
                       fg_color=self.accent if primary else FIELD,
                       hover_color=self.accent if primary else "#3a3a4a")
        options.update(kw)
        return ctk.CTkButton(parent, text=text, command=command, **options)

    def entry(self, parent, key, placeholder, **kw):
        """Поле, которое сразу пишет значение в настройки."""
        widget = ctk.CTkEntry(parent, placeholder_text=placeholder, fg_color=FIELD,
                              border_width=0, corner_radius=8, height=34, **kw)
        if self.settings[key] != "":
            widget.insert(0, str(self.settings[key]))

        def update(_=None):
            value = widget.get().strip()
            if isinstance(DEFAULTS[key], int):
                if value.isdigit() and int(value) >= 200:
                    self.settings[key] = int(value)
            else:
                self.settings[key] = value

        widget.bind("<KeyRelease>", update)
        widget.bind("<FocusOut>", update)
        return widget

    # ---------- страницы ----------
    def current_account(self):
        return next((a for a in self.settings["accounts"] if a["id"] == self.settings["account"]), None)

    def page_play(self):
        hero = ctk.CTkFrame(self.body, fg_color=CARD, corner_radius=18, height=210)
        hero.pack(fill="x", pady=(0, 14))
        hero.pack_propagate(False)
        account = self.current_account()
        nick = self.settings["nick"] or (account["name"] if account else "Гость")
        ctk.CTkLabel(hero, text=nick, font=font(34, "bold")).pack(pady=(48, 2))
        note = "свой ник" if self.settings["nick"] else ("аккаунт Microsoft" if account else "вход не выполнен")
        ctk.CTkLabel(hero, text=note, font=font(12), text_color=MUTED).pack()
        ctk.CTkLabel(hero, text=f"Fabric · {self.settings['ram']} ГБ", font=font(12),
                     text_color=self.accent).pack(pady=(14, 0))

        self.play_button = self.button(self.body, "ИГРАТЬ", self.play, height=56, font=font(20, "bold"))
        self.play_button.pack(fill="x")
        self.profile_button = self.button(self.body, "Добавить в официальный лаунчер", self.profile,
                                          primary=False, height=38)
        self.profile_button.pack(fill="x", pady=10)
        self.progress = ctk.CTkProgressBar(self.body, mode="determinate", height=6,
                                           progress_color=self.accent, fg_color=FIELD)
        self.progress.pack(fill="x", pady=(8, 6))
        self.progress.set(0)
        self.status = ctk.CTkLabel(self.body, text=self.status_text, font=font(12),
                                   text_color=MUTED, wraplength=560)
        self.status.pack()
        self.set_busy(self.busy)

    def page_accounts(self):
        self.heading("Аккаунты")
        card = self.card(title="Microsoft")
        for account in self.settings["accounts"]:
            row = ctk.CTkFrame(card, fg_color="transparent")
            row.pack(fill="x", padx=16, pady=2)
            chosen = account["id"] == self.settings["account"]
            self.button(row, account["name"], lambda i=account["id"]: self.choose("account", i),
                        primary=chosen, width=360, anchor="w").pack(side="left")
            self.button(row, "Удалить", lambda i=account["id"]: self.remove_account(i),
                        primary=False, width=90).pack(side="right")
        self.button(card, "+ Войти в аккаунт", self.add_account, primary=False).pack(anchor="w", padx=16, pady=(6, 12))

        card = self.card(title="Свой ник")
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=16)
        self.nick_entry = ctk.CTkEntry(row, placeholder_text="3–16 символов: A–Z, 0–9, _", width=360,
                                       fg_color=FIELD, border_width=0, height=34)
        self.nick_entry.pack(side="left")
        self.button(row, "Добавить", self.add_nick, width=90).pack(side="right")
        chips = ctk.CTkScrollableFrame(card, fg_color="transparent", height=80)
        chips.pack(fill="x", padx=10, pady=4)
        for nick in ["", *self.settings["nicks"]]:
            row = ctk.CTkFrame(chips, fg_color="transparent")
            row.pack(fill="x", pady=2)
            self.button(row, nick or "Ник аккаунта", lambda n=nick: self.choose("nick", n),
                        primary=nick == self.settings["nick"], width=350, anchor="w").pack(side="left")
            if nick:
                self.button(row, "×", lambda n=nick: self.remove_nick(n), primary=False, width=40).pack(side="right")
        self.hint = ctk.CTkLabel(card, text="Свой ник: одиночная игра и офлайн-серверы. Нужен вход в аккаунт.",
                                 font=font(11), text_color=MUTED)
        self.hint.pack(anchor="w", padx=16, pady=(0, 10))

    def page_settings(self):
        self.heading("Настройки")
        area = ctk.CTkScrollableFrame(self.body, fg_color="transparent")
        area.pack(fill="both", expand=True)

        card = self.card(area, "Игра")
        ram_label = ctk.CTkLabel(card, text=f"Память: {self.settings['ram']} ГБ", font=font(12))
        ram_label.pack(anchor="w", padx=16)

        def set_ram(value):
            self.settings["ram"] = int(round(value))
            ram_label.configure(text=f"Память: {self.settings['ram']} ГБ")

        slider = ctk.CTkSlider(card, from_=2, to=16, number_of_steps=14, command=set_ram,
                               progress_color=self.accent, button_color=self.accent)
        slider.set(self.settings["ram"])
        slider.pack(fill="x", padx=16, pady=(0, 8))
        row = ctk.CTkFrame(card, fg_color="transparent")
        row.pack(fill="x", padx=16, pady=4)
        ctk.CTkLabel(row, text="Окно", font=font(12)).pack(side="left", padx=(0, 10))
        self.entry(row, "width", "ширина", width=80).pack(side="left")
        ctk.CTkLabel(row, text="×").pack(side="left", padx=6)
        self.entry(row, "height", "высота", width=80).pack(side="left")
        self.switch(card, "fullscreen", "Полный экран")
        self.entry(card, "server", "Сразу зайти на сервер (адрес)").pack(fill="x", padx=16, pady=4)
        self.entry(card, "jvm", "Аргументы Java").pack(fill="x", padx=16, pady=(4, 12))

        card = self.card(area, "Лаунчер")
        self.switch(card, "hide", "Скрывать лаунчер, пока идёт игра")
        ctk.CTkLabel(card, text="Цвет оформления", font=font(12)).pack(anchor="w", padx=16)
        picker = ctk.CTkSegmentedButton(card, values=list(ACCENTS), selected_color=self.accent,
                                        command=lambda v: self.choose("accent", v))
        picker.set(self.settings["accent"])
        picker.pack(anchor="w", padx=16, pady=(2, 8))
        self.entry(card, "client_id", "Azure Client ID (см. README)").pack(fill="x", padx=16, pady=4)
        self.button(card, "Открыть папку игры", self.open_folder, primary=False).pack(anchor="w", padx=16, pady=(6, 12))

    def switch(self, parent, key, text):
        var = ctk.BooleanVar(value=self.settings[key])
        ctk.CTkSwitch(parent, text=text, variable=var, progress_color=self.accent, font=font(12),
                      command=lambda: self.settings.update({key: var.get()})).pack(anchor="w", padx=16, pady=6)

    # ---------- действия ----------
    def save(self):
        if self.busy:  # во время входа аккаунты меняет фоновый поток
            saved = core.load_settings()
            for key in ("accounts", "account"):
                if key in saved:
                    self.settings[key] = saved[key]
        core.save_settings(self.settings)

    def close(self):
        self.save()
        self.destroy()

    def choose(self, key, value):
        self.settings[key] = value
        self.save()
        self.build()

    def add_nick(self):
        nick = self.nick_entry.get().strip()
        if not core.valid_nick(nick):
            self.hint.configure(text="Ник: 3–16 символов, латиница, цифры и _", text_color="#ff6b6b")
            return
        if nick not in self.settings["nicks"]:
            self.settings["nicks"].append(nick)
        self.choose("nick", nick)

    def remove_nick(self, nick):
        self.settings["nicks"].remove(nick)
        self.choose("nick", "" if self.settings["nick"] == nick else self.settings["nick"])

    def remove_account(self, account_id):
        if self.busy:
            return
        self.settings["accounts"] = [a for a in self.settings["accounts"] if a["id"] != account_id]
        if self.settings["account"] == account_id:
            self.settings["account"] = None
        self.save()
        self.build()

    def add_account(self):
        if not self.settings["client_id"]:
            self.hint.configure(text="Сначала укажите Azure Client ID в настройках.", text_color="#ff6b6b")
            return
        client_id = self.settings["client_id"]
        self.run(lambda: core.login(client_id))

    def open_folder(self):
        core.GAME.mkdir(parents=True, exist_ok=True)
        if sys.platform == "win32":
            os.startfile(core.GAME)
        else:
            subprocess.Popen(["xdg-open", str(core.GAME)])

    def play(self):
        if not self.settings["client_id"]:
            self.status.configure(text="Для «Играть» нужен Client ID. Без него используйте кнопку ниже.")
            return
        settings = dict(self.settings)
        self.run(lambda: core.play(settings, self.send, lambda: self.events.put(("started", None))))

    def profile(self):
        ram = self.settings["ram"]
        self.run(lambda: core.add_official_profile(ram, self.send))

    def run(self, task):
        if self.busy:
            return
        self.save()
        self.set_busy(True)

        def work():
            try:
                task()
            except Exception as error:  # показываем любую ошибку в окне
                self.events.put(("status", f"Ошибка: {error or type(error).__name__}"))
            finally:
                self.events.put(("done", None))

        threading.Thread(target=work, daemon=True).start()

    def set_busy(self, busy):
        self.busy = busy
        if self.page != "Играть":
            return
        for b in (self.play_button, self.profile_button):
            b.configure(state="disabled" if busy else "normal")
        if busy:
            self.progress.configure(mode="indeterminate")
            self.progress.start()
        else:
            self.progress.stop()
            self.progress.configure(mode="determinate")
            self.progress.set(0)

    def send(self, text):
        self.events.put(("status", text))

    def poll(self):
        while not self.events.empty():
            kind, value = self.events.get()
            if kind == "status":
                self.status_text = value
                if self.page == "Играть":
                    self.status.configure(text=value)
            elif kind == "started":
                if self.settings["hide"]:
                    self.withdraw()
            else:
                self.busy = False
                # Вход мог добавить аккаунт: берём его из файла.
                saved = core.load_settings()
                for key in ("accounts", "account"):
                    if key in saved:
                        self.settings[key] = saved[key]
                self.deiconify()
                self.build()
        self.after(100, self.poll)


if __name__ == "__main__":
    App().mainloop()
