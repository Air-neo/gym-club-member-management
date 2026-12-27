# -*- coding: utf-8 -*-
"""页面基类：统一标题带与页面生命周期。"""
import tkinter as tk

from .. import theme as T
from .. import ui


class BasePage(tk.Frame):
    key = ""
    title = ""
    subtitle = ""

    def __init__(self, master, app):
        super().__init__(master, bg=T.BG)
        self.app = app
        self.db = app.db
        self.user = app.user
        self.header = ui.PageHeader(self, self.title, self.subtitle)
        self.header.pack(fill="x")
        self.body = tk.Frame(self, bg=T.BG)
        self.body.pack(fill="both", expand=True, padx=T.MARGIN,
                       pady=(T.S4, T.S4))
        self.build()

    # 子类实现
    def build(self):
        pass

    def on_show(self):
        pass

    def can_write(self):
        return self.app.can_write()

    def need_write(self):
        """写操作前的权限校验，返回 True 表示允许。"""
        if self.can_write():
            return True
        ui.message(self.app.root, "当前登录用户权限不足，该操作需要操作员及以上权限。",
                   title="权限不足", kind="warn")
        return False

    def say(self, text):
        self.app.status.set_msg(text)

    def toast(self, text, kind="success"):
        self.app.toast(text, kind)
