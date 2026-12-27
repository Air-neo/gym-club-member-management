# -*- coding: utf-8 -*-
"""用户登录界面：数据库连接 + 身份认证（系统管理中的“用户登陆”）。"""
import tkinter as tk
from tkinter import ttk

from . import theme as T
from . import ui
from .db import DBError, load_config
from .permissions import ROLE_NAMES


def password_ok(stored, entered):
    """
    口令比对。实验 14 导入的模拟数据使用 demo_hash_xxx 占位值，
    为便于演示，这里同时接受占位值原文与占位值后缀（如 admin）。
    """
    stored = stored or ""
    if stored == entered:
        return True
    if stored.startswith("demo_hash_"):
        return stored[len("demo_hash_"):] == entered
    return False


class LoginView(tk.Frame):
    """登录窗体：单列居中布局，主按钮唯一。"""

    def __init__(self, master, app):
        super().__init__(master, bg=T.BG)
        self.app = app
        self.db = app.db
        self.pack(fill="both", expand=True)
        self._build()
        self.refresh_accounts()

    # ------------------------------------------------------------------ 布局
    def _build(self):
        col = tk.Frame(self, bg=T.BG)
        col.place(relx=0.5, rely=0.5, anchor="center")

        logo = tk.Canvas(col, width=64, height=64, bg=T.BG,
                         highlightthickness=0, bd=0)
        logo.pack()
        logo.create_oval(1, 1, 63, 63, fill="#eaf2fb", outline="")
        logo.create_oval(11, 11, 53, 53, fill=T.ACCENT, outline="")
        logo.create_text(32, 28, text="FC", font=T.F(15, "bold"), fill="#ffffff")
        logo.create_text(32, 42, text="CLUB", font=T.F(7, "bold"),
                         fill="#cfe3f7")

        ui.label(col, "健身俱乐部会员管理系统", 20, bold=True).pack(pady=(14, 2))
        ui.label(col, "Fitness Club Member Management System", T.S_CAPTION,
                 fg=T.LABEL_3).pack()

        card = ui.Card(col, padding=T.S5)
        card.pack(pady=(T.S5, 0))
        card.configure(width=400, height=248)
        card.pack_propagate(False)
        c = card.content
        c.columnconfigure(1, weight=1)
        c.rowconfigure(2, minsize=T.S4)

        tk.Label(c, text="用户名", font=T.F(T.S_BODY), fg=T.LABEL_2,
                 bg=T.SURFACE, anchor="e", width=7).grid(
            row=0, column=0, sticky="e", padx=(0, T.S3), pady=T.S1 + 2)
        self.ent_user = ttk.Combobox(c, font=T.F(T.S_BODY), width=22)
        self.ent_user.grid(row=0, column=1, sticky="we", pady=T.S1 + 2)

        tk.Label(c, text="口令", font=T.F(T.S_BODY), fg=T.LABEL_2,
                 bg=T.SURFACE, anchor="e", width=7).grid(
            row=1, column=0, sticky="e", padx=(0, T.S3), pady=T.S1 + 2)
        self.ent_pwd = ttk.Entry(c, font=T.F(T.S_BODY), width=22, show="●")
        self.ent_pwd.grid(row=1, column=1, sticky="we", pady=T.S1 + 2)
        self.ent_pwd.insert(0, "admin")

        div = tk.Frame(c, bg=T.HAIRLINE, height=1)
        div.grid(row=2, column=0, columnspan=2, sticky="we", pady=T.S2)

        cfg = load_config()
        tk.Label(c, text="服务器", font=T.F(T.S_BODY), fg=T.LABEL_2,
                 bg=T.SURFACE, anchor="e", width=7).grid(
            row=3, column=0, sticky="e", padx=(0, T.S3), pady=T.S1 + 2)
        self.ent_host = ttk.Entry(c, font=T.F(T.S_BODY), width=22)
        self.ent_host.insert(0, "%s:%s" % (cfg["host"], cfg["port"]))
        self.ent_host.grid(row=3, column=1, sticky="we", pady=T.S1 + 2)

        tk.Label(c, text="数据库", font=T.F(T.S_BODY), fg=T.LABEL_2,
                 bg=T.SURFACE, anchor="e", width=7).grid(
            row=4, column=0, sticky="e", padx=(0, T.S3), pady=T.S1 + 2)
        self.ent_db = ttk.Entry(c, font=T.F(T.S_BODY), width=22)
        self.ent_db.insert(0, cfg["database"])
        self.ent_db.grid(row=4, column=1, sticky="we", pady=T.S1 + 2)

        btns = tk.Frame(col, bg=T.BG)
        btns.pack(fill="x", pady=(T.S4, 0))
        self.btn_login = ui.ActionButton(btns, "登录", self.on_login, "primary",
                                         width=400, height=34)
        self.btn_login.pack(fill="x")
        row2 = tk.Frame(btns, bg=T.BG)
        row2.pack(fill="x", pady=(T.S2, 0))
        self.btn_test = ui.ActionButton(row2, "连接测试", self.on_test,
                                        width=196, height=32)
        self.btn_test.pack(side="left")
        self.btn_quit = ui.ActionButton(row2, "退出", self.app.quit,
                                        width=196, height=32)
        self.btn_quit.pack(side="right")

        self.lbl_status = tk.Label(col, text="", font=T.F(T.S_CAPTION),
                                   fg=T.LABEL_2, bg=T.BG, anchor="w",
                                   justify="left", wraplength=400)
        self.lbl_status.pack(fill="x", pady=(T.S3, 0))
        ui.label(col, "演示账号：admin（管理员）· operator01（操作员）",
                 T.S_CAPTION, fg=T.LABEL_3, justify="left").pack(fill="x")
        ui.label(col, "clerk01（收银员）· 口令与用户名同名", T.S_CAPTION,
                 fg=T.LABEL_3, justify="left").pack(fill="x")

        for w in (self.ent_user, self.ent_pwd, self.ent_host, self.ent_db):
            w.bind("<Return>", lambda e: self.on_login())
        self.ent_pwd.focus_set()

    # ------------------------------------------------------------------ 逻辑
    def refresh_accounts(self):
        try:
            if not self.db.connected:
                self.db.connect()
            rows = self.db.query("SELECT USERNAME FROM SYS_USER ORDER BY USER_ID")[1]
            names = [r[0] for r in rows]
            self.ent_user.configure(values=names)
            if names:
                self.ent_user.set(names[0])
            info = self.db.info()
            self._set_status("已连接 %s@%s:%s　MySQL %s"
                             % (info["database"], info["host"], info["port"],
                                info["version"].split("-")[0]), ok=True)
        except DBError as exc:
            self._set_status(str(exc), ok=False)

    def _set_status(self, text, ok=True):
        self.lbl_status.config(text=text, fg=T.GREEN if ok else T.RED)

    def on_test(self):
        try:
            if not self.db.connected:
                self.db.connect()
            info = self.db.info()
            self._set_status("连接成功：%s@%s:%s　MySQL %s　%d 张表"
                             % (info["database"], info["host"], info["port"],
                                info["version"].split("-")[0],
                                len(self.db.table_counts())), ok=True)
        except DBError as exc:
            self._set_status(str(exc), ok=False)

    def on_login(self):
        username = self.ent_user.get().strip()
        pwd = self.ent_pwd.get().strip()
        if not username:
            self._set_status("请输入用户名。", ok=False)
            return
        try:
            if not self.db.connected:
                self.db.connect()
            rows = self.db.query(
                "SELECT USER_ID, USERNAME, PASSWORD, PERM_LEVEL FROM SYS_USER "
                "WHERE USERNAME = %s", (username,))[1]
        except DBError as exc:
            self._set_status(str(exc), ok=False)
            return
        if not rows:
            self._set_status("用户“%s”不存在，请检查用户名。" % username, ok=False)
            return
        uid, uname, stored, level = rows[0]
        if not password_ok(stored, pwd):
            self._set_status("口令不正确，请重新输入。", ok=False)
            return
        user = {"id": uid, "name": uname, "level": int(level),
                "role": ROLE_NAMES.get(int(level), "未知")}
        self.app.on_login_success(user)
