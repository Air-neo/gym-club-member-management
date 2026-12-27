# -*- coding: utf-8 -*-
"""消费管理：存款登记、消费登记（扣款）与余额查询。"""
import tkinter as tk
from datetime import datetime
from tkinter import ttk

from .. import theme as T
from .. import ui
from ..db import DBError
from .base import BasePage

ITEMS = ["游泳单次消费", "游泳及储物柜", "私教体验课", "健身月卡", "泳具租赁",
         "淋浴及用品"]


class ConsumePage(BasePage):
    key = "consume"
    title = "消费管理"
    subtitle = "存款登记、消费扣款与卡内余额查询"

    def build(self):
        b = self.body
        self.tabs = ui.SegmentedTabs(b, [("deposit", "存款登记"),
                                        ("consume", "消费登记"),
                                        ("balance", "余额查询")])
        self.tabs.pack(fill="both", expand=True)
        self.tab_dep = self.tabs.add("deposit")
        self.tab_use = self.tabs.add("consume")
        self.tab_bal = self.tabs.add("balance")
        self._build_deposit(self.tab_dep)
        self._build_consume(self.tab_use)
        self._build_balance(self.tab_bal)
        self.tabs.select("consume")

    # ------------------------------------------------------------- 存款登记
    def _build_deposit(self, tab):
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(1, weight=1)
        form = tk.Frame(tab, bg=T.SURFACE, highlightthickness=1,
                        highlightbackground=T.HAIRLINE)
        form.grid(row=0, column=0, sticky="we", pady=(T.S3, T.S2))
        inner = tk.Frame(form, bg=T.SURFACE)
        inner.pack(fill="x", padx=T.S4, pady=T.S3)
        tk.Label(inner, text="会员卡号", font=T.F(T.S_BODY), fg=T.LABEL_2,
                 bg=T.SURFACE).pack(side="left", padx=(0, T.S2))
        self.d_card = ttk.Combobox(inner, font=T.F(T.S_BODY), width=12)
        self.d_card.pack(side="left", padx=(0, T.S4))
        tk.Label(inner, text="存款金额", font=T.F(T.S_BODY), fg=T.LABEL_2,
                 bg=T.SURFACE).pack(side="left", padx=(0, T.S2))
        self.d_amt = ttk.Entry(inner, font=T.F(T.S_BODY), width=12)
        self.d_amt.pack(side="left", padx=(0, T.S4))
        tk.Label(inner, text="存款时间", font=T.F(T.S_BODY), fg=T.LABEL_2,
                 bg=T.SURFACE).pack(side="left", padx=(0, T.S2))
        self.d_time = ttk.Entry(inner, font=T.F(T.S_BODY), width=21)
        self.d_time.pack(side="left", padx=(0, T.S4))
        ui.ActionButton(inner, "登记存款", self.do_deposit, "primary").pack(
            side="left", padx=(0, T.S2))
        ui.ActionButton(inner, "刷新", self.refresh_deposit).pack(side="left")

        wrap = tk.Frame(tab, bg=T.BG)
        wrap.grid(row=1, column=0, sticky="nsew")
        wrap.columnconfigure(0, weight=1)
        wrap.rowconfigure(1, weight=1)
        bar = tk.Frame(wrap, bg=T.BG)
        bar.grid(row=0, column=0, sticky="we", pady=(0, 6))
        ui.label(bar, "存款记录", 13, True).pack(side="left")
        self.lbl_dep_sum = ui.label(bar, "", 11, fg=T.LABEL_2)
        self.lbl_dep_sum.pack(side="right")
        self.grid_dep = ui.DataGrid(wrap, [
            {"key": "id", "title": "记录编号", "width": 84, "anchor": "center"},
            {"key": "card", "title": "会员卡号", "width": 104},
            {"key": "name", "title": "会员姓名", "width": 84},
            {"key": "amt", "title": "存款金额(元)", "width": 116, "anchor": "e"},
            {"key": "t", "title": "存款时间", "width": 150},
        ], height=10, show_index=True)
        self.grid_dep.grid(row=1, column=0, sticky="nsew")
        self.d_card.bind("<<ComboboxSelected>>", lambda e: self._dep_hint())

    def _dep_hint(self):
        card = self.d_card.get().strip().split()[0] if self.d_card.get() else ""
        if not card:
            return
        try:
            row = self.db.query(
                "SELECT m.NAME, k.AMOUNT FROM CARD k JOIN MEMBER m "
                "ON k.MEMBER_ID=m.MEMBER_ID WHERE k.CARD_NO=%s", (card,))
            if row[1]:
                name, bal = row[1][0]
                self.say("会员 %s 当前余额 %s 元" % (name, ui.money(bal)))
        except DBError:
            pass

    def do_deposit(self):
        if not self.need_write():
            return
        card = self.d_card.get().strip().split()[0] if self.d_card.get() else ""
        amt_text = self.d_amt.get().strip()
        dep_time = self.d_time.get().strip()
        if not card:
            ui.message(self.app.root, "请选择要充值的会员卡号。",
                       "输入不完整", "warn")
            return
        try:
            amt = float(amt_text)
            if amt <= 0:
                raise ValueError
            datetime.strptime(dep_time[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            ui.message(self.app.root, "存款金额应为大于 0 的数字，存款时间格式为 "
                       "YYYY-MM-DD HH:MM:SS。", title="输入不合法", kind="warn")
            return
        try:
            with self.db.transaction() as cur:
                cur.execute("SELECT STATUS FROM CARD WHERE CARD_NO=%s", (card,))
                r = cur.fetchone()
                if not r:
                    raise DBError("会员卡 %s 不存在。" % card)
                if r[0] != "正常":
                    raise DBError("会员卡 %s 当前状态为“%s”，不能充值。"
                                  % (card, r[0]))
                cur.execute("UPDATE CARD SET AMOUNT = AMOUNT + %s "
                            "WHERE CARD_NO = %s", (amt, card))
                cur.execute("INSERT INTO DEPOSIT (CARD_NO, AMOUNT, DEP_TIME) "
                            "VALUES (%s,%s,%s)", (card, amt, dep_time))
        except DBError as exc:
            ui.message(self.app.root, str(exc), "存款失败", "error")
            return
        self.d_amt.delete(0, "end")
        self.d_time.delete(0, "end")
        self.d_time.insert(0, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self.refresh_deposit()
        self.app.refresh_status()
        self.say("会员卡 %s 存款 %s 元成功" % (card, ui.money(amt)))
        self.toast("已存入 %s 元，卡内余额已同步" % ui.money(amt))

    def refresh_deposit(self):
        try:
            cols, rows = self.db.query(
                "SELECT d.REC_ID, d.CARD_NO, m.NAME, d.AMOUNT, d.DEP_TIME "
                "FROM DEPOSIT d JOIN CARD k ON d.CARD_NO=k.CARD_NO "
                "JOIN MEMBER m ON k.MEMBER_ID=m.MEMBER_ID "
                "ORDER BY d.DEP_TIME DESC, d.REC_ID DESC")
            total = self.db.scalar("SELECT SUM(AMOUNT) FROM DEPOSIT", default=0)
        except DBError as exc:
            ui.message(self.app.root, str(exc), "查询失败", "error")
            return
        self.grid_dep.set_rows([[r[0], r[1], r[2], ui.money(r[3]), str(r[4])[:16]]
                                for r in rows])
        self.lbl_dep_sum.config(text="共 %d 笔，累计存款 %s 元"
                                % (len(rows), ui.money(total)))

    # ------------------------------------------------------------- 消费登记
    def _build_consume(self, tab):
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(2, weight=1)

        form = tk.Frame(tab, bg=T.SURFACE, highlightthickness=1,
                        highlightbackground=T.HAIRLINE)
        form.grid(row=0, column=0, sticky="we", pady=(T.S3, T.S2))
        inner = tk.Frame(form, bg=T.SURFACE)
        inner.pack(fill="x", padx=T.S4, pady=T.S3)

        def cell(r, c, text):
            tk.Label(inner, text=text, font=T.F(T.S_BODY), fg=T.LABEL_2,
                     bg=T.SURFACE, anchor="e").grid(
                row=r, column=c, sticky="e", padx=(0, T.S2), pady=T.S1 + 2)

        cell(0, 0, "会员卡号")
        self.c_card = ttk.Combobox(inner, font=T.F(T.S_BODY), width=12)
        self.c_card.grid(row=0, column=1, sticky="w", padx=(0, T.S4),
                         pady=T.S1 + 2)
        cell(0, 2, "消费项目")
        self.c_item = ttk.Combobox(inner, font=T.F(T.S_BODY), width=15,
                                   values=ITEMS)
        self.c_item.current(0)
        self.c_item.grid(row=0, column=3, sticky="w", padx=(0, T.S4),
                         pady=T.S1 + 2)
        cell(0, 4, "消费金额")
        self.c_amt = ttk.Entry(inner, font=T.F(T.S_BODY), width=12)
        self.c_amt.grid(row=0, column=5, sticky="w", pady=T.S1 + 2)

        cell(1, 0, "消费时间")
        self.c_time = ttk.Entry(inner, font=T.F(T.S_BODY), width=21)
        self.c_time.grid(row=1, column=1, sticky="w", padx=(0, T.S4),
                         pady=T.S1 + 2)
        ui.ActionButton(inner, "确认扣款", self.do_consume, "primary").grid(
            row=1, column=5, sticky="e", pady=T.S1 + 2)
        inner.columnconfigure(6, weight=1)

        info = tk.Frame(tab, bg=T.BG)
        info.grid(row=1, column=0, sticky="we", pady=(0, 6))
        self.lbl_bal = ui.label(info, "当前卡余额：—", 12, True, fg="#2c3e50")
        self.lbl_bal.pack(side="left")
        self.lbl_disc = ui.label(info, "", 11, fg=T.LABEL_2)
        self.lbl_disc.pack(side="left", padx=14)
        self.lbl_state = ui.label(info, "", 11, fg=T.LABEL_2)
        self.lbl_state.pack(side="left")

        wrap = tk.Frame(tab, bg=T.BG)
        wrap.grid(row=2, column=0, sticky="nsew")
        wrap.columnconfigure(0, weight=1)
        wrap.rowconfigure(1, weight=1)
        bar = tk.Frame(wrap, bg=T.BG)
        bar.grid(row=0, column=0, sticky="we", pady=(0, 6))
        ui.label(bar, "消费流水", 13, True).pack(side="left")
        self.lbl_use_sum = ui.label(bar, "", 11, fg=T.LABEL_2)
        self.lbl_use_sum.pack(side="right")
        self.grid_use = ui.DataGrid(wrap, [
            {"key": "id", "title": "记录编号", "width": 76, "anchor": "center"},
            {"key": "t", "title": "消费时间", "width": 130},
            {"key": "card", "title": "会员卡号", "width": 96},
            {"key": "name", "title": "会员姓名", "width": 70, "stretch": True},
            {"key": "item", "title": "消费项目", "width": 140},
            {"key": "amt", "title": "消费金额(元)", "width": 104, "anchor": "e"},
        ], height=9, show_index=True)
        self.grid_use.grid(row=1, column=0, sticky="nsew")
        self.c_card.bind("<<ComboboxSelected>>", lambda e: self._show_balance())

    def _show_balance(self):
        card = self.c_card.get().strip().split()[0] if self.c_card.get() else ""
        if not card:
            return
        try:
            cols, rows = self.db.query(
                "SELECT m.NAME, k.AMOUNT, k.DISCOUNT, k.STATUS "
                "FROM CARD k JOIN MEMBER m ON k.MEMBER_ID=m.MEMBER_ID "
                "WHERE k.CARD_NO=%s", (card,))
        except DBError:
            return
        if rows:
            name, bal, disc, st = rows[0]
            self.lbl_bal.config(text="当前卡余额：%s 元" % ui.money(bal))
            self.lbl_disc.config(text="会员：%s　折扣：%.2f" % (name, disc))
            self.lbl_state.config(
                text="卡状态：%s" % st,
                fg=T.GREEN if st == "正常" else T.RED)

    def do_consume(self):
        if not self.need_write():
            return
        card = self.c_card.get().strip().split()[0] if self.c_card.get() else ""
        item = self.c_item.get().strip()
        amt_text = self.c_amt.get().strip()
        cons_time = self.c_time.get().strip()
        if not (card and item and amt_text):
            ui.message(self.app.root, "请选择会员卡号、填写消费项目与消费金额。",
                       "输入不完整", "warn")
            return
        try:
            amt = float(amt_text)
            if amt <= 0:
                raise ValueError
            datetime.strptime(cons_time[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            ui.message(self.app.root, "消费金额应为大于 0 的数字，消费时间格式为 "
                       "YYYY-MM-DD HH:MM:SS。", title="输入不合法", kind="warn")
            return
        try:
            with self.db.transaction() as cur:
                cur.execute("SELECT AMOUNT, STATUS FROM CARD WHERE CARD_NO=%s "
                            "FOR UPDATE", (card,))
                r = cur.fetchone()
                if not r:
                    raise DBError("会员卡 %s 不存在。" % card)
                bal, status = r
                if status != "正常":
                    raise DBError("会员卡 %s 当前状态为“%s”，不能消费。"
                                  % (card, status))
                if float(bal) < amt:
                    raise DBError("卡内余额不足：当前余额 %s 元，本次消费 %s 元。\n"
                                  "请先办理存款登记。" % (ui.money(bal),
                                                      ui.money(amt)))
                cur.execute("UPDATE CARD SET AMOUNT = AMOUNT - %s "
                            "WHERE CARD_NO = %s", (amt, card))
                cur.execute("INSERT INTO CONSUME (CARD_NO, AMOUNT, CONS_TIME, "
                            "ITEM) VALUES (%s,%s,%s,%s)",
                            (card, amt, cons_time, item))
        except DBError as exc:
            ui.message(self.app.root, str(exc), "消费登记失败", "error")
            return
        self.c_amt.delete(0, "end")
        self.c_time.delete(0, "end")
        self.c_time.insert(0, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self.refresh_consume()
        self._show_balance()
        self.app.refresh_status()
        self.say("会员卡 %s 消费 %s 元，项目：%s" % (card, ui.money(amt), item))
        self.toast("已扣款 %s 元，卡内余额已同步" % ui.money(amt))

    def refresh_consume(self):
        try:
            cols, rows = self.db.query(
                "SELECT c.REC_ID, c.CONS_TIME, c.CARD_NO, m.NAME, c.ITEM, "
                "c.AMOUNT FROM CONSUME c JOIN CARD k ON c.CARD_NO=k.CARD_NO "
                "JOIN MEMBER m ON k.MEMBER_ID=m.MEMBER_ID "
                "ORDER BY c.CONS_TIME DESC, c.REC_ID DESC")
            total = self.db.scalar("SELECT SUM(AMOUNT) FROM CONSUME", default=0)
        except DBError as exc:
            ui.message(self.app.root, str(exc), "查询失败", "error")
            return
        self.grid_use.set_rows([[r[0], str(r[1])[:16], r[2], r[3], r[4],
                                 ui.money(r[5])] for r in rows])
        self.lbl_use_sum.config(text="共 %d 笔，累计消费 %s 元"
                                % (len(rows), ui.money(total)))

    # ------------------------------------------------------------- 余额查询
    def _build_balance(self, tab):
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(1, weight=1)
        srch = tk.Frame(tab, bg=T.SURFACE_2, highlightthickness=1,
                        highlightbackground=T.BORDER)
        srch.grid(row=0, column=0, sticky="we", pady=(10, 8))
        inner = tk.Frame(srch, bg=T.SURFACE_2)
        inner.pack(fill="x", padx=14, pady=10)
        ui.label(inner, "卡号 / 会员姓名", 12, bg=T.SURFACE_2).pack(
            side="left", padx=(0, 6))
        self.b_key = ttk.Entry(inner, font=T.F(T.S_BODY), width=24)
        self.b_key.pack(side="left", padx=(0, 10))
        self.b_key.bind("<Return>", lambda e: self.refresh_balance())
        ui.ActionButton(inner, "查询余额", self.refresh_balance, "accent").pack(
            side="left", padx=(0, 6))
        ui.ActionButton(inner, "显示全部", self._balance_all).pack(side="left")
        self.lbl_bal_sum = ui.label(inner, "", 11, fg=T.LABEL_2)
        self.lbl_bal_sum.pack(side="right")

        self.grid_bal = ui.DataGrid(tab, [
            {"key": "card", "title": "会员卡号", "width": 104},
            {"key": "mid", "title": "会员编号", "width": 92},
            {"key": "name", "title": "会员姓名", "width": 80},
            {"key": "type", "title": "卡类型", "width": 74},
            {"key": "dis", "title": "折扣", "width": 56, "anchor": "center"},
            {"key": "bal", "title": "卡内余额(元)", "width": 116, "anchor": "e"},
            {"key": "st", "title": "状态", "width": 70, "anchor": "center"},
        ], height=13)
        self.grid_bal.grid(row=1, column=0, sticky="nsew")

    def _balance_all(self):
        self.b_key.delete(0, "end")
        self.refresh_balance()

    def refresh_balance(self):
        key = self.b_key.get().strip()
        sql = ("SELECT k.CARD_NO, k.MEMBER_ID, m.NAME, k.TYPE, k.DISCOUNT, "
               "k.AMOUNT, k.STATUS FROM CARD k JOIN MEMBER m "
               "ON k.MEMBER_ID=m.MEMBER_ID WHERE 1=1 ")
        args = []
        if key:
            sql += "AND (k.CARD_NO LIKE %s OR m.NAME LIKE %s) "
            args += ["%" + key + "%"] * 2
        sql += "ORDER BY k.CARD_NO"
        try:
            cols, rows = self.db.query(sql, args)
        except DBError as exc:
            ui.message(self.app.root, str(exc), "查询失败", "error")
            return
        data, tags = [], []
        total = 0.0
        for c, mid, name, typ, dis, bal, st in rows:
            data.append([c, mid, name, typ, "%.2f" % dis, ui.money(bal), st])
            tags.append(None if st == "正常" else "warn")
            total += float(bal)
        self.grid_bal.set_rows(data, tags)
        self.lbl_bal_sum.config(text="共 %d 张卡，余额合计 %s 元"
                                % (len(rows), ui.money(total)))

    # ------------------------------------------------------------------ 公共
    def on_show(self):
        self.refresh()
        self.c_card.configure(values=self._card_values())
        self.d_card.configure(values=self._card_values())
        if not self.c_time.get():
            self.c_time.insert(0, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        if not self.d_time.get():
            self.d_time.insert(0, datetime.now().strftime("%Y-%m-%d %H:%M:%S"))

    def refresh(self):
        self.refresh_deposit()
        self.refresh_consume()
        self.refresh_balance()

    def _card_values(self):
        try:
            rows = self.db.query("SELECT CARD_NO FROM CARD WHERE STATUS='正常' "
                                 "ORDER BY CARD_NO")[1]
        except DBError:
            rows = []
        return [r[0] for r in rows]

    def focus_action(self, action):
        """供左侧导航定位到具体子功能。"""
        self.tabs.select({"deposit": "deposit", "consume": "consume",
                          "balance": "balance"}.get(action, "consume"))
