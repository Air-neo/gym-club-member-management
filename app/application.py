# -*- coding: utf-8 -*-
"""应用入口：创建主窗口、管理登录视图与主框架视图的切换。"""
import argparse
import json
import os
import subprocess
import sys
import tkinter as tk

from . import db as dbmod
from . import theme as T
from . import ui
from .db import DBError
from .login import LoginView
from .main_window import MainWindow
from .permissions import ROLE_NAMES, can_write as perm_can_write

APP_TITLE = "健身俱乐部会员管理系统  V1.0.0"
MAIN_SIZE = (1286, 800)
LOGIN_SIZE = (900, 648)


class Application:
    def __init__(self, user=None, page=None, action=None, geom_out=None,
                 geom=None, shot=None, delay=1.8):
        self.root = tk.Tk()
        T.init(self.root)
        self.root.configure(bg=T.BG)
        self.root.title(APP_TITLE)
        self.root.protocol("WM_DELETE_WINDOW", self.quit)
        try:
            self.root.createcommand("tk::mac::Quit", self.quit)
        except Exception:
            pass
        self.db = dbmod.get_db()
        self.user = {}
        self.main = None
        self.view = None
        self.geom_out = geom_out
        self.shot = shot
        self.delay = delay
        self._geom = geom
        if user:
            self.auto_login(user, page, action)
        else:
            self.show_login()

    # ------------------------------------------------------------------ 布局
    def _place(self, w, h):
        if self._geom:
            self.root.geometry(self._geom)
            return
        sw = self.root.winfo_screenwidth()
        sh = self.root.winfo_screenheight()
        w = min(w, sw - 24)
        h = min(h, sh - 52)
        x = max(0, (sw - w) // 2)
        y = max(24, (sh - h) // 2 - 6)
        self.root.geometry("%dx%d+%d+%d" % (w, h, x, y))

    def show_login(self):
        self.root.minsize(900, 648)
        self._place(*LOGIN_SIZE)
        self.view = LoginView(self.root, self)
        self.root.after(int(self.delay * 1000), self._after_show)

    def on_login_success(self, user):
        """登录成功后切换到主框架。"""
        self.user = user
        if self.view is not None:
            self.view.destroy()
            self.view = None
        self.root.minsize(1200, 720)
        self._place(*MAIN_SIZE)
        self.main = MainWindow(self.root, self, user)
        start_page = getattr(self, "_start_page", None) or "home"
        start_action = getattr(self, "_start_action", None)
        self.main.navigate(start_page, start_action)
        self.main.status.set_msg(
            "登录成功：欢迎 %s（%s）。数据库 %s 连接正常。"
            % (user["name"], user["role"], self.db.config["database"]))
        self.root.after(int(self.delay * 1000), self._after_show)

    def auto_login(self, username, page=None, action=None):
        """调试/截图模式：按用户名直接进入主界面。"""
        self._start_page = page
        self._start_action = action
        try:
            self.db.connect()
            rows = self.db.query(
                "SELECT USER_ID, USERNAME, PERM_LEVEL FROM SYS_USER "
                "WHERE USERNAME = %s", (username,))[1]
        except DBError as exc:
            self.root.destroy()
            raise SystemExit("数据库连接失败：%s" % exc)
        if not rows:
            self.root.destroy()
            raise SystemExit("用户 %s 不存在" % username)
        uid, uname, level = rows[0]
        self.on_login_success({"id": uid, "name": uname, "level": int(level),
                               "role": ROLE_NAMES.get(int(level), "未知")})

    # -------------------------------------------------------------- 委托给主窗体
    @property
    def status(self):
        return self.main.status if self.main else None

    def navigate(self, key, action=None):
        if self.main:
            self.main.navigate(key, action)

    def toast(self, text, kind="success"):
        try:
            ui.toast(self.root, text, kind)
        except Exception:
            pass

    # ------------------------------------------------------------------ 权限
    def can_write(self, key=None):
        key = key or (self.main.current if self.main else None)
        if not key:
            return False
        return perm_can_write(key, self.user.get("level", 1))

    def refresh_status(self):
        if self.main:
            self.main.refresh_status()

    # ------------------------------------------------------------------ 结束
    def quit(self):
        try:
            self.db.close()
        except Exception:
            pass
        try:
            self.root.destroy()
        except Exception:
            pass
        os._exit(0)

    def _after_show(self):
        self._emit_geometry()
        if self.shot:
            self._capture(self.shot)

    def _reset_hover(self):
        """截图前清除按钮/表格的悬停高亮，避免指针位置影响截图。"""
        def walk(w):
            for child in w.winfo_children():
                if hasattr(child, "_hover") and hasattr(child, "_draw"):
                    child._hover = False
                    child._pressed = False
                    child._draw()
                elif hasattr(child, "_clear_hover"):
                    child._clear_hover()
                walk(child)
        walk(self.root)

    def _capture(self, path):
        """按窗口实际位置截取界面，用于生成实验报告插图。"""
        try:
            self.root.attributes("-topmost", True)
            self.root.lift()
            self.root.update_idletasks()
            self._reset_hover()
            self.root.update()
            x = self.root.winfo_rootx()
            y = self.root.winfo_rooty()
            w = self.root.winfo_width()
            h = self.root.winfo_height()
            os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
            subprocess.run(["screencapture", "-x", "-R",
                            "%d,%d,%d,%d" % (x, y, w, h), path], check=False)
            self.root.attributes("-topmost", False)
        finally:
            self.root.after(120, self.quit)

    def _emit_geometry(self):
        if not self.geom_out:
            return
        try:
            self.root.update_idletasks()
            data = {"x": self.root.winfo_rootx(), "y": self.root.winfo_rooty(),
                    "w": self.root.winfo_width(), "h": self.root.winfo_height()}
            with open(self.geom_out, "w", encoding="utf-8") as fp:
                json.dump(data, fp)
        except Exception:
            pass

    def run(self):
        self.root.mainloop()


def main(argv=None):
    parser = argparse.ArgumentParser(description="健身俱乐部会员管理系统")
    parser.add_argument("--user", help="自动登录的用户名（调试/截图用）")
    parser.add_argument("--page", default="home", help="启动后打开的页面")
    parser.add_argument("--action", default=None, help="页面内的子功能")
    parser.add_argument("--geom-out", default=None, help="窗口几何信息输出路径")
    parser.add_argument("--geom", default=None, help="指定窗口几何，如 1286x792+13+28")
    parser.add_argument("--shot", default=None, help="截图输出路径（截图后自动退出）")
    parser.add_argument("--delay", type=float, default=1.8, help="截图前等待秒数")
    args = parser.parse_args(argv)
    app = Application(user=args.user, page=args.page, action=args.action,
                      geom_out=args.geom_out, geom=args.geom, shot=args.shot,
                      delay=args.delay)
    app.run()
