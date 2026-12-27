# -*- coding: utf-8 -*-
"""首页 / 运行总览：以指标卡与最近流水展示数据库整体状态。"""
import tkinter as tk

from .. import theme as T
from .. import ui
from ..db import DBError
from .base import BasePage


class HomePage(BasePage):
    key = "home"
    title = "运行总览"
    subtitle = "会员卡资金与消费概况"

    def build(self):
        b = self.body
        b.columnconfigure(0, weight=1)
        b.columnconfigure(1, weight=0, minsize=300)
        b.rowconfigure(0, weight=0)
        b.rowconfigure(1, weight=1)

        # ---------------------------------------------------------- 指标卡
        cards = tk.Frame(b, bg=T.BG)
        cards.grid(row=0, column=0, columnspan=2, sticky="we")
        for i in range(4):
            cards.columnconfigure(i, weight=1, uniform="kpi")
        cards.rowconfigure(0, minsize=104)
        self.k_member = ui.KpiCard(cards, "会员总数", "0", "人", "在册会员")
        self.k_card = ui.KpiCard(cards, "有效会员卡", "0", "张", "状态正常")
        self.k_balance = ui.KpiCard(cards, "卡内余额", "0.00", "元", "储值资金")
        self.k_consume = ui.KpiCard(cards, "累计消费", "0.00", "元", "全部消费流水")
        for i, w in enumerate([self.k_member, self.k_card, self.k_balance,
                               self.k_consume]):
            w.grid(row=0, column=i, sticky="nsew",
                   padx=(0, T.S3) if i < 3 else 0)

        # ---------------------------------------------------------- 最近流水
        left = tk.Frame(b, bg=T.BG)
        left.grid(row=1, column=0, sticky="nsew", pady=(T.S4, 0),
                  padx=(0, T.S3))
        left.rowconfigure(1, weight=1)
        left.columnconfigure(0, weight=1)
        head = tk.Frame(left, bg=T.BG)
        head.grid(row=0, column=0, sticky="we", pady=(0, T.S2))
        ui.label(head, "最近消费流水", T.S_SECTION, bold=True).pack(side="left")
        ui.label(head, "按消费时间倒序，最近 8 笔", T.S_CAPTION,
                 fg=T.LABEL_3).pack(side="left", padx=(T.S2, 0), pady=(3, 0))
        panel = tk.Frame(left, bg=T.SURFACE, highlightthickness=1,
                         highlightbackground=T.HAIRLINE)
        panel.grid(row=1, column=0, sticky="nsew")
        self.grid_recent = ui.DataGrid(panel, [
            {"key": "t", "title": "消费时间", "width": 150},
            {"key": "card", "title": "卡号", "width": 100},
            {"key": "name", "title": "会员", "width": 76},
            {"key": "item", "title": "消费项目", "width": 160},
            {"key": "amt", "title": "金额(元)", "width": 88, "anchor": "e"},
        ], height=8)
        self.grid_recent.pack(fill="both", expand=True)

        # ---------------------------------------------------------- 右列
        right = tk.Frame(b, bg=T.BG)
        right.grid(row=1, column=1, sticky="nsew", pady=(T.S4, 0))
        right.columnconfigure(0, weight=1)
        right.rowconfigure(0, weight=0, minsize=246)
        right.rowconfigure(1, weight=1)

        info = ui.Card(right, padding=T.S4)
        info.grid(row=0, column=0, sticky="nsew")
        c = info.content
        ui.section_title(c, "数据库对象", bg=T.SURFACE).pack(anchor="w")
        ui.label(c, "%s@%s" % (self.db.config["database"],
                               self.db.config["host"]), T.S_CAPTION,
                 fg=T.LABEL_3, bg=T.SURFACE).pack(anchor="w", pady=(1, T.S2))
        self.count_labels = {}
        for name, text in [("MEMBER", "会员信息"), ("CARD", "会员卡"),
                           ("DEPOSIT", "存款记录"), ("CONSUME", "消费记录"),
                           ("BAN_LOG", "禁用记录"), ("SYS_USER", "系统用户")]:
            row = tk.Frame(c, bg=T.SURFACE)
            row.pack(fill="x", pady=2)
            ui.label(row, text, T.S_BODY, fg=T.LABEL, bg=T.SURFACE).pack(
                side="left")
            lbl = ui.label(row, "0", T.S_BODY, fg=T.LABEL_2, bg=T.SURFACE)
            lbl.pack(side="right")
            self.count_labels[name] = lbl

        quick = ui.Card(right, padding=T.S4)
        quick.grid(row=1, column=0, sticky="nsew", pady=(T.S3, 0))
        q = quick.content
        ui.section_title(q, "快捷操作", bg=T.SURFACE).pack(anchor="w",
                                                         pady=(0, T.S1))
        for text, target in [("会员信息管理", "member"), ("会员卡发放", "card"),
                             ("消费登记", "consume"), ("统计报表", "query")]:
            self._nav_row(q, text, target)

    def _nav_row(self, parent, text, target):
        row = tk.Frame(parent, bg=T.SURFACE, cursor="hand2")
        row.pack(fill="x")
        name = tk.Label(row, text=text, font=T.F(T.S_BODY), fg=T.ACCENT_TEXT,
                        bg=T.SURFACE, anchor="w", padx=2, pady=5)
        name.pack(side="left")
        arrow = tk.Label(row, text="›", font=T.F(T.S_SECTION), fg=T.LABEL_3,
                         bg=T.SURFACE, padx=6)
        arrow.pack(side="right")
        for w in (row, name, arrow):
            w.bind("<Button-1>", lambda e, t=target: self.app.navigate(t))
            w.bind("<Enter>", lambda e: [x.config(bg=T.SURFACE_3)
                                         for x in (row, name, arrow)])
            w.bind("<Leave>", lambda e: [x.config(bg=T.SURFACE)
                                         for x in (row, name, arrow)])
        return row

    # ------------------------------------------------------------------ 数据
    def on_show(self):
        self.refresh()

    def refresh(self):
        db = self.db
        try:
            n_member = db.scalar("SELECT COUNT(*) FROM MEMBER", default=0)
            n_all = db.scalar("SELECT COUNT(*) FROM CARD", default=1)
            n_card = db.scalar("SELECT COUNT(*) FROM CARD WHERE STATUS='正常'",
                               default=0)
            balance = db.scalar("SELECT SUM(AMOUNT) FROM CARD", default=0)
            total_consume = db.scalar("SELECT SUM(AMOUNT) FROM CONSUME",
                                      default=0)
            self.k_member.set(str(n_member), "在册会员 %d 人" % n_member)
            self.k_card.set(str(n_card), "共发卡 %d 张" % n_all)
            self.k_balance.set(ui.money(balance), "储值资金总额")
            self.k_consume.set(ui.money(total_consume), "全部消费流水")

            rows = db.query(
                "SELECT c.CONS_TIME, c.CARD_NO, m.NAME, c.ITEM, c.AMOUNT "
                "FROM CONSUME c JOIN CARD k ON c.CARD_NO = k.CARD_NO "
                "JOIN MEMBER m ON k.MEMBER_ID = m.MEMBER_ID "
                "ORDER BY c.CONS_TIME DESC LIMIT 8")[1]
            self.grid_recent.set_rows(
                [[str(t)[:16], card, name, item, ui.money(amt)]
                 for t, card, name, item, amt in rows])

            counts = db.table_counts()
            for name, lbl in self.count_labels.items():
                lbl.config(text="%d 条" % counts.get(name, 0))
            info = db.info()
            self.header.set_right("%s · MySQL %s" % (info["database"],
                                                     info["version"].split("-")[0]))
            self.header.lbl_sub.config(
                text="%s　|　登录用户 %s（%s）"
                % (self.subtitle, self.user.get("name", "-"),
                   self.user.get("role", "-")))
        except DBError as exc:
            ui.message(self.app.root, str(exc), "数据读取失败", "error")
