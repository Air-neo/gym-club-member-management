# -*- coding: utf-8 -*-
"""会员卡管理：发卡、续费、挂失/禁用、解禁与退卡。"""
import re
import tkinter as tk
from datetime import datetime
from tkinter import ttk

from .. import theme as T
from .. import ui
from ..db import DBError
from .base import BasePage

SQL_CARD = ("SELECT k.CARD_NO, k.MEMBER_ID, m.NAME, k.AMOUNT, k.DISCOUNT, "
            "k.TYPE, k.STATUS, k.OPEN_TIME "
            "FROM CARD k JOIN MEMBER m ON k.MEMBER_ID = m.MEMBER_ID ")
CARD_TYPES = ["储值卡", "折扣卡"]
CARD_STATUS = ["正常", "禁用", "已退卡"]


class CardPage(BasePage):
    key = "card"
    title = "会员卡管理"
    subtitle = "会员卡发放、续费充值、挂失禁用与退卡处理"

    def build(self):
        self.mode = "none"
        b = self.body
        b.columnconfigure(0, weight=1)
        b.rowconfigure(2, weight=1)

        # ------------------------------------------------------------ 操作区
        ops = tk.Frame(b, bg=T.BG)
        ops.grid(row=0, column=0, columnspan=2, sticky="we", pady=(0, 8))
        self.btn_new = ui.ActionButton(ops, "会员卡发放", self.on_new, "accent")
        self.btn_renew = ui.ActionButton(ops, "续费充值", self.on_renew)
        self.btn_ban = ui.ActionButton(ops, "挂失 / 禁用", self.on_ban)
        self.btn_unban = ui.ActionButton(ops, "解除禁用", self.on_unban)
        self.btn_refund = ui.ActionButton(ops, "退卡", self.on_refund, "danger")
        for w in (self.btn_new, self.btn_renew, self.btn_ban, self.btn_unban,
                  self.btn_refund):
            w.pack(side="left", padx=(0, 6))
        self.lbl_count = ui.label(ops, "", 11, fg=T.LABEL_2)
        self.lbl_count.pack(side="right")

        # ------------------------------------------------------------ 查询条
        srch = tk.Frame(b, bg=T.SURFACE_2, highlightthickness=1,
                        highlightbackground=T.BORDER)
        srch.grid(row=1, column=0, columnspan=2, sticky="we", pady=(0, 10))
        inner = tk.Frame(srch, bg=T.SURFACE_2)
        inner.pack(fill="x", padx=12, pady=8)
        ui.label(inner, "卡状态", 12, bg=T.SURFACE_2).pack(side="left", padx=(0, 6))
        self.cmb_status = ttk.Combobox(inner, values=["全部"] + CARD_STATUS,
                                       state="readonly", width=9, font=T.F(T.S_BODY))
        self.cmb_status.current(0)
        self.cmb_status.bind("<<ComboboxSelected>>", lambda e: self.refresh())
        self.cmb_status.pack(side="left", padx=(0, 14))
        ui.label(inner, "卡号 / 会员编号 / 姓名", 12,
                 bg=T.SURFACE_2).pack(side="left", padx=(0, 6))
        self.ent_key = ttk.Entry(inner, width=24, font=T.F(T.S_BODY))
        self.ent_key.pack(side="left", padx=(0, 10))
        self.ent_key.bind("<Return>", lambda e: self.refresh())
        ui.ActionButton(inner, "查询", self.refresh, "accent").pack(
            side="left", padx=(0, 6))
        ui.ActionButton(inner, "重置", self.on_reset).pack(side="left")

        # ------------------------------------------------------------ 数据表
        self.grid = ui.DataGrid(b, [
            {"key": "no", "title": "卡号", "width": 96},
            {"key": "name", "title": "会员姓名", "width": 68, "stretch": True},
            {"key": "amt", "title": "卡内金额(元)", "width": 96, "anchor": "e"},
            {"key": "dis", "title": "折扣", "width": 48, "anchor": "center"},
            {"key": "type", "title": "卡类型", "width": 68},
            {"key": "st", "title": "卡状态", "width": 64, "anchor": "center"},
            {"key": "open", "title": "开卡时间", "width": 124},
        ], height=12, on_select=self.on_select, on_double=self.on_renew)
        self.grid.grid(row=2, column=0, sticky="nsew", padx=(0, 10))

        # ------------------------------------------------------------ 操作面板
        self.panel = tk.Frame(b, bg=T.SURFACE, highlightthickness=1,
                              highlightbackground=T.BORDER, width=336)
        self.panel.grid(row=2, column=1, sticky="ns")
        self.panel.pack_propagate(False)
        head = tk.Frame(self.panel, bg=T.SURFACE_3, height=38)
        head.pack(fill="x")
        head.pack_propagate(False)
        self.lbl_head = ui.label(head, "业务操作", 12, True, fg="#2c3e50",
                                 bg=T.SURFACE_3)
        self.lbl_head.pack(side="left", padx=12, pady=9)

        self.holder = tk.Frame(self.panel, bg=T.SURFACE)
        self.holder.pack(fill="both", expand=True, padx=14, pady=12)
        self.forms = {}
        self._build_new_form()
        self._build_renew_form()
        self._build_ban_form()
        self._build_idle()
        self.show_form("idle")

    # -------------------------------------------------------------- 各子表单
    def _build_new_form(self):
        f = tk.Frame(self.holder, bg=T.SURFACE)
        f.columnconfigure(1, weight=1)
        ui.label(f, "为会员办理新卡，填写卡号、卡类型与初始金额。", 11,
                 fg=T.LABEL_2, bg=T.SURFACE, justify="left", anchor="w",
                 wraplength=300).grid(row=0, column=0, columnspan=2, sticky="w",
                                      pady=(0, 8))
        self.n_no = ui.Field(f, 1, 0, "卡　　号", ttk.Entry(f, font=T.F(T.S_BODY)))
        self.n_member = ui.Field(f, 2, 0, "所属会员",
                                 ttk.Combobox(f, font=T.F(T.S_BODY), state="readonly"))
        self.n_type = ui.Field(f, 3, 0, "卡类型",
                               ttk.Combobox(f, font=T.F(T.S_BODY), state="readonly",
                                            values=CARD_TYPES))
        self.n_type.widget.current(0)
        self.n_dis = ui.Field(f, 4, 0, "折　　扣", ttk.Entry(f, font=T.F(T.S_BODY)))
        self.n_amt = ui.Field(f, 5, 0, "初始金额", ttk.Entry(f, font=T.F(T.S_BODY)))
        self.n_time = ui.Field(f, 6, 0, "开卡时间", ttk.Entry(f, font=T.F(T.S_BODY)))
        b = tk.Frame(f, bg=T.SURFACE)
        b.grid(row=7, column=0, columnspan=2, sticky="we", pady=(12, 0))
        ui.ActionButton(b, "确认发卡", self.do_new, "accent").pack(
            side="left", padx=(0, 6))
        ui.ActionButton(b, "取消", lambda: self.show_form("idle")).pack(side="left")
        self.forms["new"] = f

    def _build_renew_form(self):
        f = tk.Frame(self.holder, bg=T.SURFACE)
        f.columnconfigure(1, weight=1)
        ui.label(f, "为选中会员卡充值，充值金额累加到卡内余额，并写入存款记录。",
                 11, fg=T.LABEL_2, bg=T.SURFACE, justify="left", anchor="w",
                 wraplength=300).grid(row=0, column=0, columnspan=2, sticky="w",
                                      pady=(0, 8))
        self.r_no = ui.Field(f, 1, 0, "卡　　号", ttk.Entry(f, font=T.F(T.S_BODY)))
        self.r_bal = ui.Field(f, 2, 0, "当前余额", ttk.Entry(f, font=T.F(T.S_BODY)))
        self.r_amt = ui.Field(f, 3, 0, "充值金额", ttk.Entry(f, font=T.F(T.S_BODY)))
        self.r_time = ui.Field(f, 4, 0, "存款时间", ttk.Entry(f, font=T.F(T.S_BODY)))
        self.r_no.widget.configure(state="disabled")
        self.r_bal.widget.configure(state="disabled")
        b = tk.Frame(f, bg=T.SURFACE)
        b.grid(row=5, column=0, columnspan=2, sticky="we", pady=(12, 0))
        ui.ActionButton(b, "确认充值", self.do_renew, "accent").pack(
            side="left", padx=(0, 6))
        ui.ActionButton(b, "取消", lambda: self.show_form("idle")).pack(side="left")
        self.forms["renew"] = f

    def _build_ban_form(self):
        f = tk.Frame(self.holder, bg=T.SURFACE)
        f.columnconfigure(1, weight=1)
        ui.label(f, "登记挂失或临时禁用，卡状态置为“禁用”并写入禁用记录。",
                 11, fg=T.LABEL_2, bg=T.SURFACE, justify="left", anchor="w",
                 wraplength=300).grid(row=0, column=0, columnspan=2, sticky="w",
                                      pady=(0, 8))
        self.b_no = ui.Field(f, 1, 0, "卡　　号", ttk.Entry(f, font=T.F(T.S_BODY)))
        self.b_reason = ui.Field(f, 2, 0, "禁用原因",
                                 ttk.Entry(f, font=T.F(T.S_BODY)))
        self.b_reason.widget.configure(width=20)
        self.b_no.widget.configure(state="disabled")
        b = tk.Frame(f, bg=T.SURFACE)
        b.grid(row=3, column=0, columnspan=2, sticky="we", pady=(12, 0))
        ui.ActionButton(b, "确认禁用", self.do_ban, "danger").pack(
            side="left", padx=(0, 6))
        ui.ActionButton(b, "取消", lambda: self.show_form("idle")).pack(side="left")
        self.forms["ban"] = f

    def _build_idle(self):
        f = tk.Frame(self.holder, bg=T.SURFACE)
        ui.label(f, "请选择操作", 13, True, bg=T.SURFACE).pack(anchor="w",
                                                            pady=(4, 10))
        tips = ["点击「会员卡发放」为新会员办卡；",
                "选中表格中的会员卡后，可续费充值、",
                "挂失禁用、解除禁用或退卡；",
                "写操作均在事务中执行，余额与流水一致。"]
        for t in tips:
            ui.label(f, "· " + t, 11, fg="#54616e", bg=T.SURFACE, anchor="w",
                     justify="left").pack(fill="x", pady=1)
        self.forms["idle"] = f

    def show_form(self, name):
        for key, frame in self.forms.items():
            frame.pack_forget()
        self.forms[name].pack(fill="both", expand=True)
        self.mode = name
        titles = {"new": "新增会员卡", "renew": "续费充值",
                  "ban": "挂失 / 禁用", "idle": "业务操作"}
        self.lbl_head.config(text=titles.get(name, "业务操作"))

    # -------------------------------------------------------------- 数据加载
    def on_show(self):
        self.refresh()

    def refresh(self):
        self._load_members()
        sql = SQL_CARD + "WHERE 1=1 "
        args = []
        status = self.cmb_status.get()
        if status in CARD_STATUS:
            sql += "AND k.STATUS = %s "
            args.append(status)
        key = self.ent_key.get().strip()
        if key:
            sql += ("AND (k.CARD_NO LIKE %s OR k.MEMBER_ID LIKE %s "
                    "OR m.NAME LIKE %s) ")
            args += ["%" + key + "%"] * 3
        sql += "ORDER BY k.CARD_NO"
        try:
            cols, rows = self.db.query(sql, args)
        except DBError as exc:
            ui.message(self.app.root, str(exc), "查询失败", "error")
            return
        data, tags = [], []
        for no, mid, name, amt, dis, typ, st, open_t in rows:
            data.append([no, name, ui.money(amt), "%.2f" % dis, typ, st,
                         str(open_t)[:16]])
            tags.append("warn" if st == "禁用" else None)
        self.grid.set_rows(data, tags)
        self.lbl_count.config(text="共 %d 张会员卡" % len(data))

    def _load_members(self):
        try:
            rows = self.db.query("SELECT MEMBER_ID, NAME FROM MEMBER "
                                 "ORDER BY MEMBER_ID")[1]
        except DBError:
            rows = []
        self._members = rows
        vals = ["%s  %s" % (mid, name) for mid, name in rows]
        self.n_member.widget.configure(values=vals)
        if vals and not self.n_member.get():
            self.n_member.widget.current(0)

    # ------------------------------------------------------------------ 操作
    def _selected_card(self):
        """返回选中会员卡的完整记录（从数据库读取，避免依赖表格列顺序）。"""
        row = self.grid.selected_row()
        if not row:
            ui.message(self.app.root, "请先在表格中选中一张会员卡。",
                       title="未选择记录", kind="warn")
            return None
        try:
            rec = self.db.query(
                "SELECT CARD_NO, AMOUNT, DISCOUNT, TYPE, STATUS, OPEN_TIME, "
                "MEMBER_ID FROM CARD WHERE CARD_NO=%s", (row[0],))[1]
        except DBError as exc:
            ui.message(self.app.root, str(exc), "读取失败", "error")
            return None
        if not rec:
            return None
        no, amt, dis, typ, st, open_t, mid = rec[0]
        return {"no": no, "amt": amt, "dis": dis, "type": typ, "status": st,
                "open": open_t, "member": mid}

    def on_new(self):
        if not self.need_write():
            return
        self.n_no.set(self._next_card_no())
        self.n_dis.set("1.00")
        self.n_amt.set("500.00")
        self.n_time.set(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self._load_members()
        self.show_form("new")
        self.say("进入发卡状态，请选择会员并填写卡信息")

    def _next_card_no(self):
        try:
            ids = [r[0] for r in self.db.query("SELECT CARD_NO FROM CARD")[1]]
            nums = [int(re.sub(r"\D", "", i) or 0) for i in ids]
            return "C%d" % (max(nums) + 1 if nums else 1)
        except DBError:
            return "C2026001"

    def do_new(self):
        if not self.need_write():
            return
        no = self.n_no.get().strip()
        mid_text = self.n_member.get().strip()
        typ = self.n_type.get().strip()
        dis = self.n_dis.get().strip()
        amt = self.n_amt.get().strip()
        open_t = self.n_time.get().strip()

        if not (no and mid_text and typ and dis and amt and open_t):
            ui.message(self.app.root, "请完整填写卡号、所属会员、卡类型、折扣、"
                       "初始金额与开卡时间。", title="输入不完整", kind="warn")
            return
        mid = mid_text.split()[0]
        try:
            dis_v, amt_v = float(dis), float(amt)
            if not 0 < dis_v <= 1:
                raise ValueError
            if amt_v < 0:
                raise ValueError
        except ValueError:
            ui.message(self.app.root, "折扣应为 0~1 之间的小数（1.00 表示不打折），"
                       "金额应为非负数。", title="数值不合法", kind="warn")
            return
        try:
            datetime.strptime(open_t[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            ui.message(self.app.root, "开卡时间格式应为 YYYY-MM-DD HH:MM:SS。",
                       title="格式错误", kind="warn")
            return

        try:
            with self.db.transaction() as cur:
                cur.execute(
                    "INSERT INTO CARD (CARD_NO, AMOUNT, DISCOUNT, TYPE, STATUS, "
                    "OPEN_TIME, MEMBER_ID) VALUES (%s,%s,%s,%s,'正常',%s,%s)",
                    (no, amt_v, dis_v, typ, open_t, mid))
                if amt_v > 0:
                    cur.execute(
                        "INSERT INTO DEPOSIT (CARD_NO, AMOUNT, DEP_TIME) "
                        "VALUES (%s,%s,%s)", (no, amt_v, open_t))
        except DBError as exc:
            ui.message(self.app.root, str(exc), "发卡失败", "error")
            return
        self.show_form("idle")
        self.refresh()
        self.app.refresh_status()
        self.say("已为会员 %s 发放会员卡 %s" % (mid, no))
        self.toast("会员卡 %s 发放成功，初始金额 %s 元" % (no, ui.money(amt_v)))

    def on_renew(self):
        row = self._selected_card()
        if not row:
            return
        if not self.need_write():
            return
        if row["status"] != "正常":
            ui.message(self.app.root,
                       "会员卡 %s 当前状态为“%s”，不能充值。请先解禁。"
                       % (row["no"], row["status"]), title="状态不允许",
                       kind="warn")
            return
        self.r_no.set(row["no"])
        self.r_bal.set(ui.money(row["amt"]))
        self.r_amt.set("200.00")
        self.r_time.set(datetime.now().strftime("%Y-%m-%d %H:%M:%S"))
        self.show_form("renew")
        self.r_amt.widget.focus_set()

    def do_renew(self):
        if not self.need_write():
            return
        no = self.r_no.get().strip()
        amt_text = self.r_amt.get().strip()
        dep_time = self.r_time.get().strip()
        try:
            amt = float(amt_text)
            if amt <= 0:
                raise ValueError
            datetime.strptime(dep_time[:19], "%Y-%m-%d %H:%M:%S")
        except ValueError:
            ui.message(self.app.root, "充值金额应为大于 0 的数字，"
                       "存款时间格式为 YYYY-MM-DD HH:MM:SS。",
                       title="输入不合法", kind="warn")
            return
        try:
            with self.db.transaction() as cur:
                cur.execute("UPDATE CARD SET AMOUNT = AMOUNT + %s "
                            "WHERE CARD_NO = %s", (amt, no))
                cur.execute("INSERT INTO DEPOSIT (CARD_NO, AMOUNT, DEP_TIME) "
                            "VALUES (%s,%s,%s)", (no, amt, dep_time))
        except DBError as exc:
            ui.message(self.app.root, str(exc), "充值失败", "error")
            return
        self.show_form("idle")
        self.refresh()
        self.app.refresh_status()
        self.say("会员卡 %s 充值 %s 元成功" % (no, ui.money(amt)))
        self.toast("会员卡 %s 已充值 %s 元" % (no, ui.money(amt)))

    def on_ban(self):
        row = self._selected_card()
        if not row:
            return
        if not self.need_write():
            return
        if row["status"] != "正常":
            ui.message(self.app.root, "只有状态为“正常”的会员卡才能挂失或禁用。"
                       "当前状态：%s" % row["status"], title="状态不允许",
                       kind="warn")
            return
        self.b_no.set(row["no"])
        self.b_reason.set("")
        self.show_form("ban")
        self.b_reason.widget.focus_set()

    def do_ban(self):
        if not self.need_write():
            return
        no = self.b_no.get().strip()
        reason = self.b_reason.get().strip()
        if not reason:
            ui.message(self.app.root, "请填写禁用原因（挂失、停用说明等）。",
                       title="原因不能为空", kind="warn")
            return
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with self.db.transaction() as cur:
                cur.execute("INSERT INTO BAN_LOG (CARD_NO, REASON, BAN_TIME, "
                            "UNBAN_TIME) VALUES (%s,%s,%s,NULL)",
                            (no, reason, now))
                cur.execute("UPDATE CARD SET STATUS='禁用' WHERE CARD_NO=%s",
                            (no,))
        except DBError as exc:
            ui.message(self.app.root, str(exc), "禁用失败", "error")
            return
        self.show_form("idle")
        self.refresh()
        self.say("会员卡 %s 已禁用：%s" % (no, reason))
        self.toast("会员卡 %s 已禁用" % no)

    def on_unban(self):
        row = self._selected_card()
        if not row:
            return
        if not self.need_write():
            return
        if row["status"] != "禁用":
            ui.message(self.app.root, "只有“禁用”状态的会员卡才能解除禁用。",
                       title="状态不允许", kind="warn")
            return
        if not ui.confirm(self.app.root, "确定解除会员卡 %s 的禁用状态吗？"
                          % row["no"], "解除禁用"):
            return
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with self.db.transaction() as cur:
                cur.execute("UPDATE BAN_LOG SET UNBAN_TIME=%s WHERE CARD_NO=%s "
                            "AND UNBAN_TIME IS NULL", (now, row["no"]))
                cur.execute("UPDATE CARD SET STATUS='正常' WHERE CARD_NO=%s",
                            (row["no"],))
        except DBError as exc:
            ui.message(self.app.root, str(exc), "解禁失败", "error")
            return
        self.refresh()
        self.say("会员卡 %s 已解除禁用" % row["no"])
        self.toast("会员卡 %s 已解除禁用" % row["no"])

    def on_refund(self):
        row = self._selected_card()
        if not row:
            return
        if not self.need_write():
            return
        if row["status"] == "已退卡":
            ui.message(self.app.root, "该会员卡已办理退卡。",
                       title="状态不允许", kind="warn")
            return
        if not ui.confirm(self.app.root,
                          "确定为会员卡 %s（余额 %s 元）办理退卡吗？\n退卡后该卡不可"
                          "再使用，但历史存款、消费与禁用记录保留。"
                          % (row["no"], ui.money(row["amt"])), "退卡确认"):
            return
        try:
            self.db.execute("UPDATE CARD SET STATUS='已退卡' WHERE CARD_NO=%s",
                            (row["no"],))
        except DBError as exc:
            ui.message(self.app.root, str(exc), "退卡失败", "error")
            return
        self.refresh()
        self.say("会员卡 %s 已退卡" % row["no"])
        self.toast("会员卡 %s 已退卡，消费记录保留" % row["no"])

    def on_reset(self):
        self.cmb_status.current(0)
        self.ent_key.delete(0, "end")
        self.refresh()

    def on_select(self):
        row = self.grid.selected_row()
        if row:
            self.say("当前选中会员卡：%s ｜ 余额 %s 元 ｜ 状态 %s"
                     % (row[0], row[2], row[5]))
