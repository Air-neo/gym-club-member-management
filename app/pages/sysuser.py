# -*- coding: utf-8 -*-
"""系统管理：系统用户维护与角色权限设置。"""
import re
import tkinter as tk
from tkinter import ttk

from .. import theme as T
from .. import ui
from ..db import DBError
from ..permissions import PERMISSIONS, ROLE_NAMES, FUNC_NAMES
from .base import BasePage


class SysUserPage(BasePage):
    key = "system"
    title = "系统管理"
    subtitle = "系统用户维护与角色权限设置"

    def build(self):
        self.mode = "none"
        b = self.body
        b.columnconfigure(0, weight=1)
        b.columnconfigure(1, weight=0, minsize=340)
        b.rowconfigure(1, weight=1, minsize=286)
        b.rowconfigure(2, weight=0, minsize=176)

        # ------------------------------------------------------------ 操作区
        ops = tk.Frame(b, bg=T.BG)
        ops.grid(row=0, column=0, columnspan=2, sticky="we", pady=(0, T.S3))
        self.btn_new = ui.ActionButton(ops, "新增用户", self.on_new, "primary")
        self.btn_save = ui.ActionButton(ops, "保存", self.on_save)
        self.btn_del = ui.ActionButton(ops, "删除用户", self.on_delete,
                                       "destructive")
        self.btn_refresh = ui.ActionButton(ops, "刷新", self.refresh)
        for w in (self.btn_new, self.btn_save, self.btn_del, self.btn_refresh):
            w.pack(side="left", padx=(0, T.S2))
        self.btn_save.set_enabled(False)
        ui.label(ops, "仅管理员可维护系统用户", T.S_CAPTION,
                 fg=T.LABEL_3).pack(side="right")

        # ------------------------------------------------------------ 用户表
        panel = tk.Frame(b, bg=T.SURFACE, highlightthickness=1,
                         highlightbackground=T.HAIRLINE)
        panel.grid(row=1, column=0, sticky="nsew", padx=(0, T.S3))
        self.grid = ui.DataGrid(panel, [
            {"key": "id", "title": "用户编号", "width": 90},
            {"key": "name", "title": "用户名", "width": 120},
            {"key": "pwd", "title": "口令", "width": 150},
            {"key": "lv", "title": "权限等级", "width": 80, "anchor": "center"},
            {"key": "role", "title": "角色", "width": 90, "anchor": "center"},
        ], height=5, on_select=self.on_select, on_double=self.on_edit)
        self.grid.pack(fill="both", expand=True)

        # ------------------------------------------------------------ 用户表单
        card = ui.Card(b, padding=T.S4)
        card.grid(row=1, column=1, sticky="nsew")
        c = card.content
        self.lbl_head = ui.section_title(c, "用户资料", bg=T.SURFACE)
        self.lbl_head.pack(anchor="w", pady=(0, T.S2))
        fields = tk.Frame(c, bg=T.SURFACE)
        fields.pack(fill="x")
        fields.columnconfigure(1, weight=1)
        self.f_id = ui.Field(fields, 0, 0, "用户编号",
                             ttk.Entry(fields, font=T.F(T.S_BODY)))
        self.f_name = ui.Field(fields, 1, 0, "用户名",
                               ttk.Entry(fields, font=T.F(T.S_BODY)))
        self.f_pwd = ui.Field(fields, 2, 0, "口令",
                              ttk.Entry(fields, font=T.F(T.S_BODY)))
        self.f_lv = ui.Field(fields, 3, 0, "权限等级",
                             ttk.Combobox(fields, font=T.F(T.S_BODY),
                                          state="readonly",
                                          values=["1 — 收银员", "2 — 操作员",
                                                  "3 — 管理员"]))
        self.f_lv.widget.current(1)
        btns = tk.Frame(c, bg=T.SURFACE)
        btns.pack(fill="x", pady=(T.S3, 0))
        ui.ActionButton(btns, "保存", self.on_save, "primary").pack(side="left",
                                                                  padx=(0, T.S2))
        ui.ActionButton(btns, "取消", self.on_cancel).pack(side="left")

        # ---------------------------------------------------------- 权限矩阵
        matrix_card = ui.Card(b, padding=T.S4)
        matrix_card.grid(row=2, column=0, columnspan=2, sticky="nsew",
                         pady=(T.S3, 0))
        m = matrix_card.content
        head = tk.Frame(m, bg=T.SURFACE)
        head.pack(fill="x")
        ui.section_title(head, "角色权限矩阵", bg=T.SURFACE).pack(side="left")
        ui.label(head, "√ 可读写　○ 仅查询　— 无权限", T.S_CAPTION,
                 fg=T.LABEL_3, bg=T.SURFACE).pack(side="left", padx=(T.S2, 0))

        matrix = tk.Frame(m, bg=T.SURFACE)
        matrix.pack(fill="both", expand=True, pady=(T.S2, 0))
        funcs = ["member", "card", "consume", "query", "system"]
        heads = ["角色"] + [FUNC_NAMES[f] for f in funcs]
        for j, text in enumerate(heads):
            tk.Label(matrix, text=text, font=T.F(T.S_CAPTION, "bold"),
                     fg=T.LABEL_3, bg=T.SURFACE, padx=8, pady=2,
                     anchor="w" if j == 0 else "center").grid(
                row=0, column=j, sticky="nsew")
        for i, lv in enumerate([3, 2, 1]):
            tk.Label(matrix, text="%d — %s" % (lv, ROLE_NAMES[lv]),
                     font=T.F(T.S_BODY), fg=T.LABEL, bg=T.SURFACE, padx=8,
                     pady=2, anchor="w").grid(row=i + 1, column=0, sticky="nsew")
            for j, f in enumerate(funcs):
                v = PERMISSIONS[lv].get(f, 0)
                symbol, color = {2: ("√", T.GREEN), 1: ("○", T.ORANGE),
                                 0: ("—", T.LABEL_3)}[v]
                tk.Label(matrix, text=symbol, font=T.F(T.S_BODY, "bold"),
                         fg=color, bg=T.SURFACE, pady=2).grid(
                    row=i + 1, column=j + 1, sticky="nsew")
        for j in range(len(heads)):
            matrix.columnconfigure(j, weight=1 if j == 0 else 1)

        self._set_state(False)

    # ------------------------------------------------------------------ 状态
    def _set_state(self, on):
        for f in (self.f_id, self.f_name, self.f_pwd, self.f_lv):
            try:
                f.widget.configure(state="normal" if on else "disabled")
            except tk.TclError:
                pass
        if on:
            self.f_lv.widget.configure(state="readonly")
        self.btn_save.set_enabled(on)

    def on_show(self):
        self.refresh()

    def refresh(self):
        try:
            rows = self.db.query(
                "SELECT USER_ID, USERNAME, PASSWORD, PERM_LEVEL FROM SYS_USER "
                "ORDER BY USER_ID")[1]
        except DBError as exc:
            ui.message(self.app.root, str(exc), "查询失败", "error")
            return
        self.grid.set_rows([[uid, uname, pwd, lv, ROLE_NAMES.get(lv, "未知")]
                            for uid, uname, pwd, lv in rows])

    # ------------------------------------------------------------------ 操作
    def on_new(self):
        if not self._guard():
            return
        self.mode = "new"
        self._set_state(True)
        for f in (self.f_id, self.f_name, self.f_pwd):
            f.set("")
        self.f_id.set(self._next_id())
        self.f_lv.widget.current(1)
        self.lbl_head.config(text="新增系统用户")
        self.f_name.widget.focus_set()

    def _next_id(self):
        try:
            ids = [r[0] for r in self.db.query("SELECT USER_ID FROM SYS_USER")[1]]
            nums = [int(re.sub(r"\D", "", i) or 0) for i in ids]
            return "U%03d" % (max(nums) + 1 if nums else 1)
        except DBError:
            return "U004"

    def on_edit(self):
        row = self.grid.selected_row()
        if not row or not self._guard():
            return
        self.mode = "edit"
        self._set_state(True)
        self.f_id.set(row[0])
        self.f_name.set(row[1])
        self.f_pwd.set(row[2])
        self.f_lv.widget.current([1, 2, 3].index(row[3]))
        self.f_id.widget.configure(state="disabled")
        self.lbl_head.config(text="修改用户 · %s" % row[0])
        self.f_name.widget.focus_set()

    def _guard(self):
        if self.app.user.get("level", 0) < 3:
            ui.message(self.app.root, "只有权限等级为 3（管理员）的用户才能维护系统用户。",
                       title="权限不足", kind="warn")
            return False
        return True

    def on_save(self):
        if not self._guard():
            return
        uid = self.f_id.get().strip()
        uname = self.f_name.get().strip()
        pwd = self.f_pwd.get().strip()
        lv_text = self.f_lv.get()
        if not (uid and uname and pwd and lv_text):
            ui.message(self.app.root, "用户编号、用户名、口令与权限等级均不能为空。",
                       title="输入不完整", kind="warn")
            return
        lv = int(lv_text.split()[0])
        try:
            if self.mode == "new":
                self.db.execute("INSERT INTO SYS_USER (USER_ID, USERNAME, "
                                "PASSWORD, PERM_LEVEL) VALUES (%s,%s,%s,%s)",
                                (uid, uname, pwd, lv))
                msg = "用户 %s 已新增（%s）" % (uname, ROLE_NAMES.get(lv, ""))
            elif self.mode == "edit":
                self.db.execute("UPDATE SYS_USER SET USERNAME=%s, PASSWORD=%s, "
                                "PERM_LEVEL=%s WHERE USER_ID=%s",
                                (uname, pwd, lv, uid))
                msg = "用户 %s 的资料与权限已更新" % uname
            else:
                return
        except DBError as exc:
            ui.message(self.app.root, str(exc), "保存失败", "error")
            return
        self.mode = "none"
        self._set_state(False)
        self.lbl_head.config(text="用户资料")
        self.refresh()
        self.say(msg)
        self.toast(msg)

    def on_cancel(self):
        self.mode = "none"
        self._set_state(False)
        self.lbl_head.config(text="用户资料")

    def on_delete(self):
        row = self.grid.selected_row()
        if not row:
            ui.message(self.app.root, "请先选中要删除的用户。", "未选择记录", "warn")
            return
        if not self._guard():
            return
        if row[0] == self.user.get("id"):
            ui.message(self.app.root, "不能删除当前正在登录的用户。",
                       title="操作被拒绝", kind="warn")
            return
        admins = self.db.scalar("SELECT COUNT(*) FROM SYS_USER "
                                "WHERE PERM_LEVEL=3", default=0)
        if row[3] == 3 and admins <= 1:
            ui.message(self.app.root, "系统中至少需要保留一名管理员，不能删除。",
                       title="操作被拒绝", kind="warn")
            return
        if not ui.confirm(self.app.root, "确定删除用户“%s”吗？此操作不可撤销。"
                          % row[1], "删除用户"):
            return
        try:
            self.db.execute("DELETE FROM SYS_USER WHERE USER_ID=%s", (row[0],))
        except DBError as exc:
            ui.message(self.app.root, str(exc), "删除失败", "error")
            return
        self.refresh()
        self.say("已删除用户 %s" % row[1])
        self.toast("已删除用户 %s" % row[1])

    def on_select(self):
        row = self.grid.selected_row()
        if row:
            self.say("当前选中用户：%s ｜ 权限等级 %d（%s）"
                     % (row[1], row[3], row[4]))
