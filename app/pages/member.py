# -*- coding: utf-8 -*-
"""会员管理：会员信息查询、新增、修改与删除（数据编辑主界面）。"""
import re
import tkinter as tk
from datetime import datetime
from tkinter import ttk

from .. import theme as T
from .. import ui
from ..db import DBError
from .base import BasePage

QUERY_FIELDS = {"全部": None, "会员编号": "MEMBER_ID", "姓名": "NAME",
                "联系电话": "PHONE", "证件编号": "ID_NO"}

BASE_SQL = ("SELECT m.MEMBER_ID, m.NAME, m.PHONE, m.ID_NO, m.REG_TIME, "
            "(SELECT COUNT(*) FROM CARD k WHERE k.MEMBER_ID = m.MEMBER_ID) AS C, "
            "IFNULL((SELECT SUM(k.AMOUNT) FROM CARD k "
            "       WHERE k.MEMBER_ID = m.MEMBER_ID), 0) AS B "
            "FROM MEMBER m ")


class MemberPage(BasePage):
    key = "member"
    title = "会员信息管理"
    subtitle = "会员资料的新增、修改、删除与条件查询"

    def build(self):
        self.mode = "none"
        b = self.body
        b.columnconfigure(0, weight=1)
        b.rowconfigure(2, weight=1)

        # ------------------------------------------------------------ 操作区
        ops = tk.Frame(b, bg=T.BG)
        ops.grid(row=0, column=0, columnspan=2, sticky="we", pady=(0, 8))
        self.btn_new = ui.ActionButton(ops, "新增会员", self.on_new, "primary")
        self.btn_save = ui.ActionButton(ops, "保存", self.on_save)
        self.btn_cancel = ui.ActionButton(ops, "取消", self.on_cancel)
        self.btn_del = ui.ActionButton(ops, "删除", self.on_delete,
                                       "destructive")
        self.btn_refresh = ui.ActionButton(ops, "刷新", self.refresh)
        for w in (self.btn_new, self.btn_save, self.btn_cancel, self.btn_del,
                  self.btn_refresh):
            w.pack(side="left", padx=(0, T.S2))
        self.btn_refresh.pack(side="left", padx=(0, 6))
        self.btn_save.set_enabled(False)
        self.btn_cancel.set_enabled(False)
        self.lbl_count = ui.label(ops, "", 11, fg=T.LABEL_2)
        self.lbl_count.pack(side="right", padx=(0, 4))

        # ------------------------------------------------------------ 查询条
        srch = tk.Frame(b, bg=T.SURFACE_2, highlightthickness=1,
                        highlightbackground=T.BORDER)
        srch.grid(row=1, column=0, columnspan=2, sticky="we", pady=(0, 10))
        inner = tk.Frame(srch, bg=T.SURFACE_2)
        inner.pack(fill="x", padx=12, pady=8)
        ui.label(inner, "查询字段", 12, bg=T.SURFACE_2).pack(side="left", padx=(0, 6))
        self.cmb_field = ttk.Combobox(inner, values=list(QUERY_FIELDS.keys()),
                                      state="readonly", width=10,
                                      font=T.F(T.S_BODY))
        self.cmb_field.current(0)
        self.cmb_field.pack(side="left", padx=(0, 14))
        ui.label(inner, "关键字", 12, bg=T.SURFACE_2).pack(side="left", padx=(0, 6))
        self.ent_key = ttk.Entry(inner, width=26, font=T.F(T.S_BODY))
        self.ent_key.pack(side="left", padx=(0, 10))
        self.ent_key.bind("<Return>", lambda e: self.refresh())
        ui.ActionButton(inner, "查询", self.refresh, "accent").pack(
            side="left", padx=(0, 6))
        ui.ActionButton(inner, "重置", self.on_reset).pack(side="left")

        # ------------------------------------------------------------ 数据表
        self.grid = ui.DataGrid(b, [
            {"key": "id", "title": "会员编号", "width": 92},
            {"key": "name", "title": "姓名", "width": 72, "stretch": True},
            {"key": "phone", "title": "联系电话", "width": 104},
            {"key": "time", "title": "注册时间", "width": 140},
            {"key": "cnt", "title": "持卡数", "width": 64, "anchor": "center"},
        ], height=12, on_select=self.on_select, on_double=self.on_edit)
        self.grid.grid(row=2, column=0, sticky="nsew", padx=(0, 10))

        # ------------------------------------------------------------ 编辑区
        form = tk.Frame(b, bg=T.SURFACE, highlightthickness=1,
                        highlightbackground=T.BORDER, width=332)
        form.grid(row=2, column=1, sticky="ns")
        form.pack_propagate(False)
        head = tk.Frame(form, bg=T.SURFACE_3, height=38)
        head.pack(fill="x")
        head.pack_propagate(False)
        self.lbl_form = ui.label(head, "会员资料编辑", 12, True, fg="#2c3e50",
                                 bg=T.SURFACE_3)
        self.lbl_form.pack(side="left", padx=12, pady=9)

        fields = tk.Frame(form, bg=T.SURFACE)
        fields.pack(fill="x", padx=12, pady=10)
        fields.columnconfigure(1, weight=1)
        self.f_id = ui.Field(fields, 0, 0, "会员编号",
                             ttk.Entry(fields, font=T.F(T.S_BODY)))
        self.f_name = ui.Field(fields, 1, 0, "姓　　名",
                               ttk.Entry(fields, font=T.F(T.S_BODY)))
        self.f_phone = ui.Field(fields, 2, 0, "联系电话",
                                ttk.Entry(fields, font=T.F(T.S_BODY)))
        self.f_idno = ui.Field(fields, 3, 0, "证件编号",
                               ttk.Entry(fields, font=T.F(T.S_BODY)))
        self.f_time = ui.Field(fields, 4, 0, "注册时间",
                               ttk.Entry(fields, font=T.F(T.S_BODY)))
        self.fields = [self.f_id, self.f_name, self.f_phone, self.f_idno,
                       self.f_time]

        tip = tk.Frame(form, bg=T.SURFACE)
        tip.pack(fill="x", padx=12)
        ui.label(tip, "注册时间格式：YYYY-MM-DD HH:MM:SS\n会员编号为主键，"
                      "创建后不可修改。", 11, fg=T.LABEL_2, bg=T.SURFACE,
                 justify="left", anchor="w", wraplength=300).pack(anchor="w")

        self._set_form_state(False)

    # ------------------------------------------------------------------ 状态
    def _set_form_state(self, on):
        for f in self.fields:
            f.widget.configure(state="normal" if on else "disabled")
        self.btn_save.set_enabled(on)
        self.btn_cancel.set_enabled(on)

    def _clear_form(self):
        for f in self.fields:
            f.widget.configure(state="normal")
            f.set("")
        self.f_id.set(self._next_id())
        self.f_time.set(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def _next_id(self):
        try:
            ids = [r[0] for r in self.db.query(
                "SELECT MEMBER_ID FROM MEMBER")[1]]
            nums = [int(re.sub(r"\D", "", i) or 0) for i in ids]
            return "M%d" % (max(nums) + 1 if nums else 1)
        except DBError:
            return "M2026001"

    def on_show(self):
        self.refresh()

    # ------------------------------------------------------------------ 查询
    def refresh(self):
        field = self.cmb_field.get()
        key = self.ent_key.get().strip()
        sql, args = BASE_SQL, []
        if key and QUERY_FIELDS.get(field):
            col = QUERY_FIELDS[field]
            sql += "WHERE m.%s LIKE %%s " % col
            args.append("%" + key + "%")
        elif key:
            sql += ("WHERE m.MEMBER_ID LIKE %s OR m.NAME LIKE %s "
                    "OR m.PHONE LIKE %s OR m.ID_NO LIKE %s ")
            args = ["%" + key + "%"] * 4
        sql += "ORDER BY m.MEMBER_ID"
        try:
            cols, rows = self.db.query(sql, args)
        except DBError as exc:
            ui.message(self.app.root, str(exc), "查询失败", "error")
            return
        data, tags = [], []
        for mid, name, phone, idno, reg, cnt, bal in rows:
            data.append([mid, name, phone, str(reg)[:16], cnt])
            tags.append("warn" if cnt == 0 else None)
        self.grid.set_rows(data, tags)
        self.lbl_count.config(text="共 %d 条记录" % len(data))
        self.say("查询完成，共 %d 条会员记录" % len(data))

    def on_reset(self):
        self.cmb_field.current(0)
        self.ent_key.delete(0, "end")
        self.refresh()

    # ------------------------------------------------------------------ 操作
    def on_new(self):
        if not self.need_write():
            return
        self.mode = "new"
        self._clear_form()
        self.f_id.widget.configure(state="normal")
        self.lbl_form.config(text="新增会员")
        self._set_form_state(True)
        self.grid.clear_selection()
        self.f_name.widget.focus_set()
        self.say("进入新增状态，请填写会员资料")

    def on_edit(self):
        row = self.grid.selected_row()
        if not row:
            return
        if not self.need_write():
            return
        mid = row[0]
        try:
            rec = self.db.query("SELECT NAME, PHONE, ID_NO, REG_TIME FROM MEMBER "
                                "WHERE MEMBER_ID=%s", (mid,))[1]
        except DBError as exc:
            ui.message(self.app.root, str(exc), "读取失败", "error")
            return
        if not rec:
            return
        name, phone, idno, reg = rec[0]
        self.mode = "edit"
        self.f_id.set(mid)
        self.f_name.set(name)
        self.f_phone.set(phone)
        self.f_idno.set(idno)
        self.f_time.set(str(reg)[:19])
        self.lbl_form.config(text="修改会员 · %s" % mid)
        self._set_form_state(True)
        self.f_id.widget.configure(state="disabled")
        self.f_name.widget.focus_set()
        self.say("正在修改会员 %s（%s）" % (row[0], row[1]))

    def on_save(self):
        if not self.need_write():
            return
        mid = self.f_id.get().strip()
        name = self.f_name.get().strip()
        phone = self.f_phone.get().strip()
        idno = self.f_idno.get().strip()
        reg = self.f_time.get().strip()

        if not (mid and name and phone and idno and reg):
            ui.message(self.app.root, "会员编号、姓名、联系电话、证件编号与注册时间"
                       "均不能为空。", title="输入不完整", kind="warn")
            return
        if not re.fullmatch(r"1\d{10}", phone):
            if not ui.confirm(self.app.root,
                              "联系电话“%s”不是 11 位手机号格式，是否仍然保存？"
                              % phone, "格式提示"):
                return
        try:
            datetime.strptime(reg[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            ui.message(self.app.root, "注册时间格式不正确，应为 YYYY-MM-DD HH:MM:SS。",
                       title="格式错误", kind="warn")
            return

        try:
            if self.mode == "new":
                self.db.execute(
                    "INSERT INTO MEMBER (MEMBER_ID, NAME, PHONE, ID_NO, REG_TIME) "
                    "VALUES (%s, %s, %s, %s, %s)", (mid, name, phone, idno, reg))
                msg = "会员 %s（%s）已新增。" % (mid, name)
            elif self.mode == "edit":
                self.db.execute(
                    "UPDATE MEMBER SET NAME=%s, PHONE=%s, ID_NO=%s, REG_TIME=%s "
                    "WHERE MEMBER_ID=%s", (name, phone, idno, reg, mid))
                msg = "会员 %s 的资料已更新。" % mid
            else:
                return
        except DBError as exc:
            ui.message(self.app.root, str(exc), "保存失败", "error")
            return

        self.mode = "none"
        self._set_form_state(False)
        self.lbl_form.config(text="会员资料编辑")
        self.refresh()
        self.app.refresh_status()
        self.say(msg)
        self.toast(msg)

    def on_cancel(self):
        self.mode = "none"
        self._set_form_state(False)
        for f in self.fields:
            f.set("")
        self.lbl_form.config(text="会员资料编辑")
        self.say("已取消编辑")

    def on_delete(self):
        row = self.grid.selected_row()
        if not row:
            ui.message(self.app.root, "请先在表格中选中要删除的会员记录。",
                       title="未选择记录", kind="warn")
            return
        if not self.need_write():
            return
        mid, name = row[0], row[1]
        try:
            cnt = self.db.scalar("SELECT COUNT(*) FROM CARD WHERE MEMBER_ID=%s",
                                 (mid,), default=0)
        except DBError:
            cnt = 0
        if cnt:
            ui.message(self.app.root,
                       "会员 %s（%s）名下还有 %d 张会员卡，受外键约束（CARD.MEMBER_ID）"
                       "限制不能直接删除。\n请先在“会员卡管理”中处理其会员卡。"
                       % (mid, name, cnt), title="删除被拒绝", kind="error")
            return
        if not ui.confirm(self.app.root,
                          "确定要删除会员 %s（%s）吗？\n此操作不可撤销。" % (mid, name),
                          "删除确认"):
            return
        try:
            self.db.execute("DELETE FROM MEMBER WHERE MEMBER_ID=%s", (mid,))
        except DBError as exc:
            ui.message(self.app.root, str(exc), "删除失败", "error")
            return
        self.on_cancel()
        self.refresh()
        self.app.refresh_status()
        self.say("已删除会员 %s" % mid)
        self.toast("会员 %s 已删除" % mid)

    def on_select(self):
        row = self.grid.selected_row()
        if row and self.mode == "none":
            self.say("当前选中：%s ｜ %s ｜ %s" % (row[0], row[1], row[2]))
