# -*- coding: utf-8 -*-
"""查询统计：会员综合查询、消费明细查询与统计分析报表。"""
import tkinter as tk
from tkinter import ttk

from .. import theme as T
from .. import ui
from ..db import DBError
from .base import BasePage


class QueryPage(BasePage):
    key = "query"
    title = "查询统计"
    subtitle = "会员综合查询、消费明细检索与统计分析报表"

    def build(self):
        self.tabs = ui.SegmentedTabs(self.body, [("member", "会员查询"),
                                                ("detail", "消费明细"),
                                                ("report", "统计报表")])
        self.tabs.pack(fill="both", expand=True)
        self.tab_member = self.tabs.add("member")
        self.tab_detail = self.tabs.add("detail")
        self.tab_report = self.tabs.add("report")
        self._build_member(self.tab_member)
        self._build_detail(self.tab_detail)
        self._build_report(self.tab_report)
        self.tabs.select("member")

    # ------------------------------------------------------------- 会员查询
    def _build_member(self, tab):
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(1, weight=1)
        srch = tk.Frame(tab, bg=T.SURFACE_2, highlightthickness=1,
                        highlightbackground=T.BORDER)
        srch.grid(row=0, column=0, sticky="we", pady=(10, 8))
        inner = tk.Frame(srch, bg=T.SURFACE_2)
        inner.pack(fill="x", padx=14, pady=9)
        ui.label(inner, "会员编号", 12, bg=T.SURFACE_2).pack(side="left", padx=(0, 5))
        self.q_id = ttk.Entry(inner, font=T.F(T.S_BODY), width=12)
        self.q_id.pack(side="left", padx=(0, 12))
        ui.label(inner, "姓名", 12, bg=T.SURFACE_2).pack(side="left", padx=(0, 5))
        self.q_name = ttk.Entry(inner, font=T.F(T.S_BODY), width=10)
        self.q_name.pack(side="left", padx=(0, 12))
        ui.label(inner, "电话", 12, bg=T.SURFACE_2).pack(side="left", padx=(0, 5))
        self.q_phone = ttk.Entry(inner, font=T.F(T.S_BODY), width=12)
        self.q_phone.pack(side="left", padx=(0, 12))
        ui.label(inner, "注册日期起", 11, bg=T.SURFACE_2).pack(side="left", padx=(0, 5))
        self.q_d1 = ttk.Entry(inner, font=T.F(T.S_BODY), width=11)
        self.q_d1.pack(side="left", padx=(0, 6))
        ui.label(inner, "至", 11, bg=T.SURFACE_2).pack(side="left", padx=(0, 6))
        self.q_d2 = ttk.Entry(inner, font=T.F(T.S_BODY), width=11)
        self.q_d2.pack(side="left", padx=(0, 12))
        ui.ActionButton(inner, "查询", self.do_member_query, "accent").pack(
            side="left", padx=(0, 6))
        ui.ActionButton(inner, "重置", self.reset_member).pack(side="left")

        wrap = tk.Frame(tab, bg=T.BG)
        wrap.grid(row=1, column=0, sticky="nsew")
        wrap.columnconfigure(0, weight=1)
        wrap.rowconfigure(1, weight=1)
        bar = tk.Frame(wrap, bg=T.BG)
        bar.grid(row=0, column=0, sticky="we", pady=(0, 6))
        ui.label(bar, "会员及其持卡情况（会员表左连接会员卡表）", 13, True
                 ).pack(side="left")
        self.lbl_q1 = ui.label(bar, "", 11, fg=T.LABEL_2)
        self.lbl_q1.pack(side="right")
        self.grid_q1 = ui.DataGrid(wrap, [
            {"key": "id", "title": "会员编号", "width": 96},
            {"key": "name", "title": "姓名", "width": 76, "stretch": True},
            {"key": "phone", "title": "联系电话", "width": 108},
            {"key": "idno", "title": "证件编号", "width": 130},
            {"key": "t", "title": "注册时间", "width": 138},
            {"key": "cnt", "title": "持卡数", "width": 62, "anchor": "center"},
            {"key": "bal", "title": "卡内余额(元)", "width": 104, "anchor": "e"},
        ], height=12)
        self.grid_q1.grid(row=1, column=0, sticky="nsew")

    def do_member_query(self):
        sql = ("SELECT m.MEMBER_ID, m.NAME, m.PHONE, m.ID_NO, m.REG_TIME, "
               "COUNT(k.CARD_NO), IFNULL(SUM(k.AMOUNT), 0) "
               "FROM MEMBER m LEFT JOIN CARD k ON m.MEMBER_ID = k.MEMBER_ID "
               "WHERE 1=1 ")
        args = []
        if self.q_id.get().strip():
            sql += "AND m.MEMBER_ID LIKE %s "
            args.append("%" + self.q_id.get().strip() + "%")
        if self.q_name.get().strip():
            sql += "AND m.NAME LIKE %s "
            args.append("%" + self.q_name.get().strip() + "%")
        if self.q_phone.get().strip():
            sql += "AND m.PHONE LIKE %s "
            args.append("%" + self.q_phone.get().strip() + "%")
        if self.q_d1.get().strip():
            sql += "AND m.REG_TIME >= %s "
            args.append(self.q_d1.get().strip() + " 00:00:00")
        if self.q_d2.get().strip():
            sql += "AND m.REG_TIME <= %s "
            args.append(self.q_d2.get().strip() + " 23:59:59")
        sql += "GROUP BY m.MEMBER_ID, m.NAME, m.PHONE, m.ID_NO, m.REG_TIME " \
               "ORDER BY m.MEMBER_ID"
        try:
            cols, rows = self.db.query(sql, args)
        except DBError as exc:
            ui.message(self.app.root, str(exc), "查询失败", "error")
            return
        data = [[r[0], r[1], r[2], r[3], str(r[4])[:19], r[5], ui.money(r[6])]
                for r in rows]
        self.grid_q1.set_rows(data)
        total = sum(float(r[6]) for r in rows)
        self.lbl_q1.config(text="命中 %d 位会员，余额合计 %s 元"
                           % (len(rows), ui.money(total)))
        self.say("会员查询完成：%d 条" % len(rows))

    def reset_member(self):
        for e in (self.q_id, self.q_name, self.q_phone, self.q_d1, self.q_d2):
            e.delete(0, "end")
        self.do_member_query()

    # ------------------------------------------------------------- 消费明细
    def _build_detail(self, tab):
        tab.columnconfigure(0, weight=1)
        tab.rowconfigure(1, weight=1)
        srch = tk.Frame(tab, bg=T.SURFACE_2, highlightthickness=1,
                        highlightbackground=T.BORDER)
        srch.grid(row=0, column=0, sticky="we", pady=(10, 8))
        inner = tk.Frame(srch, bg=T.SURFACE_2)
        inner.pack(fill="x", padx=14, pady=9)
        ui.label(inner, "卡号/姓名", 12, bg=T.SURFACE_2).pack(side="left", padx=(0, 5))
        self.w_key = ttk.Entry(inner, font=T.F(T.S_BODY), width=14)
        self.w_key.pack(side="left", padx=(0, 12))
        ui.label(inner, "起始日期", 11, bg=T.SURFACE_2).pack(side="left", padx=(0, 5))
        self.w_d1 = ttk.Entry(inner, font=T.F(T.S_BODY), width=11)
        self.w_d1.pack(side="left", padx=(0, 6))
        ui.label(inner, "结束日期", 11, bg=T.SURFACE_2).pack(side="left", padx=(0, 5))
        self.w_d2 = ttk.Entry(inner, font=T.F(T.S_BODY), width=11)
        self.w_d2.pack(side="left", padx=(0, 12))
        ui.label(inner, "消费项目", 11, bg=T.SURFACE_2).pack(side="left", padx=(0, 5))
        self.w_item = ttk.Entry(inner, font=T.F(T.S_BODY), width=13)
        self.w_item.pack(side="left", padx=(0, 12))
        ui.ActionButton(inner, "查询明细", self.do_detail_query, "accent").pack(
            side="left", padx=(0, 6))
        ui.ActionButton(inner, "重置", self.reset_detail).pack(side="left")

        wrap = tk.Frame(tab, bg=T.BG)
        wrap.grid(row=1, column=0, sticky="nsew")
        wrap.columnconfigure(0, weight=1)
        wrap.rowconfigure(1, weight=1)
        bar = tk.Frame(wrap, bg=T.BG)
        bar.grid(row=0, column=0, sticky="we", pady=(0, 6))
        ui.label(bar, "消费明细（消费表连接会员卡表、会员表）", 13, True
                 ).pack(side="left")
        self.lbl_q2 = ui.label(bar, "", 11, fg=T.LABEL_2)
        self.lbl_q2.pack(side="right")
        self.grid_q2 = ui.DataGrid(wrap, [
            {"key": "id", "title": "记录编号", "width": 80, "anchor": "center"},
            {"key": "t", "title": "消费时间", "width": 148},
            {"key": "mid", "title": "会员编号", "width": 92},
            {"key": "name", "title": "会员姓名", "width": 80},
            {"key": "card", "title": "会员卡号", "width": 100},
            {"key": "item", "title": "消费项目", "width": 140, "stretch": True},
            {"key": "amt", "title": "消费金额(元)", "width": 110, "anchor": "e"},
        ], height=12, show_index=True)
        self.grid_q2.grid(row=1, column=0, sticky="nsew")

    def do_detail_query(self):
        sql = ("SELECT c.REC_ID, c.CONS_TIME, m.MEMBER_ID, m.NAME, c.CARD_NO, "
               "c.ITEM, c.AMOUNT FROM CONSUME c "
               "JOIN CARD k ON c.CARD_NO = k.CARD_NO "
               "JOIN MEMBER m ON k.MEMBER_ID = m.MEMBER_ID WHERE 1=1 ")
        args = []
        key = self.w_key.get().strip()
        if key:
            sql += "AND (c.CARD_NO LIKE %s OR m.NAME LIKE %s) "
            args += ["%" + key + "%"] * 2
        if self.w_d1.get().strip():
            sql += "AND c.CONS_TIME >= %s "
            args.append(self.w_d1.get().strip() + " 00:00:00")
        if self.w_d2.get().strip():
            sql += "AND c.CONS_TIME <= %s "
            args.append(self.w_d2.get().strip() + " 23:59:59")
        if self.w_item.get().strip():
            sql += "AND c.ITEM LIKE %s "
            args.append("%" + self.w_item.get().strip() + "%")
        sql += "ORDER BY c.CONS_TIME DESC"
        try:
            cols, rows = self.db.query(sql, args)
        except DBError as exc:
            ui.message(self.app.root, str(exc), "查询失败", "error")
            return
        self._detail_rows = rows
        data = [[r[0], str(r[1])[:19], r[2], r[3], r[4], r[5], ui.money(r[6])]
                for r in rows]
        self.grid_q2.set_rows(data)
        total = sum(float(r[6]) for r in rows)
        self.lbl_q2.config(text="共 %d 笔，金额合计 %s 元"
                           % (len(rows), ui.money(total)))
        self.say("消费明细查询完成：%d 笔，合计 %s 元" % (len(rows), ui.money(total)))

    def reset_detail(self):
        for e in (self.w_key, self.w_d1, self.w_d2, self.w_item):
            e.delete(0, "end")
        self.do_detail_query()

    # ------------------------------------------------------------- 统计报表
    def _build_report(self, tab):
        tab.columnconfigure(0, weight=1)
        tab.columnconfigure(1, weight=1)
        tab.rowconfigure(1, weight=1)
        tab.rowconfigure(2, weight=1)

        # 汇总条
        band = tk.Frame(tab, bg=T.SURFACE_2, highlightthickness=1,
                        highlightbackground=T.BORDER)
        band.grid(row=0, column=0, columnspan=2, sticky="we", pady=(10, 8))
        inner = tk.Frame(band, bg=T.SURFACE_2)
        inner.pack(fill="x", padx=14, pady=9)
        self.rep_labels = {}
        for key, text in [("member", "会员总数"), ("card", "会员卡总数"),
                          ("deposit", "存款合计"), ("consume", "消费合计"),
                          ("balance", "卡内余额合计")]:
            box = tk.Frame(inner, bg=T.SURFACE_2)
            box.pack(side="left", padx=(0, 26))
            ui.label(box, text, 11, fg=T.LABEL_2, bg=T.SURFACE_2).pack(anchor="w")
            lbl = ui.label(box, "—", 15, True, fg=T.ACCENT_DARK, bg=T.SURFACE_2)
            lbl.pack(anchor="w")
            self.rep_labels[key] = lbl
        ui.ActionButton(inner, "刷新报表", self.refresh_report, "accent").pack(
            side="right")

        specs = [
            (1, 0, "各卡类型发卡与余额统计",
             [{"key": "a", "title": "卡类型", "width": 80, "stretch": True},
              {"key": "b", "title": "发卡数", "width": 62, "anchor": "center"},
              {"key": "c", "title": "余额合计", "width": 90, "anchor": "e"}]),
            (1, 1, "消费项目金额排行",
             [{"key": "a", "title": "消费项目", "width": 130, "stretch": True},
              {"key": "b", "title": "笔数", "width": 56, "anchor": "center"},
              {"key": "c", "title": "金额合计", "width": 90, "anchor": "e"}]),
            (2, 0, "月度消费统计",
             [{"key": "a", "title": "月份", "width": 80, "stretch": True},
              {"key": "b", "title": "笔数", "width": 62, "anchor": "center"},
              {"key": "c", "title": "消费金额", "width": 90, "anchor": "e"}]),
            (2, 1, "会员消费排行（前 5 名）",
             [{"key": "a", "title": "会员", "width": 120, "stretch": True},
              {"key": "b", "title": "消费笔数", "width": 70, "anchor": "center"},
              {"key": "c", "title": "消费金额", "width": 90, "anchor": "e"}]),
        ]
        self.report_grids = {}
        for r, c, title, cols in specs:
            cell = tk.Frame(tab, bg=T.BG)
            cell.grid(row=r, column=c, sticky="nsew",
                      padx=(0, 6) if c == 0 else (6, 0),
                      pady=(0, 6) if r == 1 else (6, 0))
            cell.columnconfigure(0, weight=1)
            cell.rowconfigure(1, weight=1)
            ui.label(cell, title, 12, True).grid(row=0, column=0, sticky="w",
                                                pady=(0, 5))
            g = ui.DataGrid(cell, cols, height=5)
            g.grid(row=1, column=0, sticky="nsew")
            self.report_grids[title] = g

    def refresh_report(self):
        db = self.db
        try:
            self.rep_labels["member"].config(
                text=str(db.scalar("SELECT COUNT(*) FROM MEMBER", default=0)))
            self.rep_labels["card"].config(
                text=str(db.scalar("SELECT COUNT(*) FROM CARD", default=0)))
            self.rep_labels["deposit"].config(
                text=ui.money(db.scalar("SELECT SUM(AMOUNT) FROM DEPOSIT", default=0)))
            self.rep_labels["consume"].config(
                text=ui.money(db.scalar("SELECT SUM(AMOUNT) FROM CONSUME", default=0)))
            self.rep_labels["balance"].config(
                text=ui.money(db.scalar("SELECT SUM(AMOUNT) FROM CARD", default=0)))

            g1 = self.report_grids["各卡类型发卡与余额统计"]
            g1.set_rows([[r[0], r[1], ui.money(r[2])] for r in db.query(
                "SELECT TYPE, COUNT(*), SUM(AMOUNT) FROM CARD "
                "GROUP BY TYPE ORDER BY COUNT(*) DESC")[1]])

            g2 = self.report_grids["消费项目金额排行"]
            g2.set_rows([[r[0], r[1], ui.money(r[2])] for r in db.query(
                "SELECT ITEM, COUNT(*), SUM(AMOUNT) FROM CONSUME "
                "GROUP BY ITEM ORDER BY SUM(AMOUNT) DESC")[1]])

            g3 = self.report_grids["月度消费统计"]
            g3.set_rows([[r[0], r[1], ui.money(r[2])] for r in db.query(
                "SELECT DATE_FORMAT(CONS_TIME, '%Y-%m') AS M, COUNT(*), "
                "SUM(AMOUNT) FROM CONSUME GROUP BY M ORDER BY M")[1]])

            g4 = self.report_grids["会员消费排行（前 5 名）"]
            g4.set_rows([["%s %s" % (r[0], r[1]), r[2], ui.money(r[3])]
                         for r in db.query(
                    "SELECT m.MEMBER_ID, m.NAME, COUNT(*), SUM(c.AMOUNT) "
                    "FROM CONSUME c JOIN CARD k ON c.CARD_NO=k.CARD_NO "
                    "JOIN MEMBER m ON k.MEMBER_ID=m.MEMBER_ID "
                    "GROUP BY m.MEMBER_ID, m.NAME "
                    "ORDER BY SUM(c.AMOUNT) DESC LIMIT 5")[1]])
        except DBError as exc:
            ui.message(self.app.root, str(exc), "报表统计失败", "error")

    # ------------------------------------------------------------------ 公共
    def on_show(self):
        self.do_member_query()
        self.do_detail_query()
        self.refresh_report()

    def focus_action(self, action):
        self.tabs.select({"member": "member", "detail": "detail",
                          "report": "report"}.get(action, "member"))
