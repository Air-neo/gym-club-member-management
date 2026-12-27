# -*- coding: utf-8 -*-
"""版权页：系统信息、开发者信息、运行环境与版权声明。"""
import tkinter as tk

from .. import theme as T
from .. import ui
from .base import BasePage

APP_NAME = "健身俱乐部会员管理系统"
APP_EN = "Fitness Club Member Management System"
VERSION = "V1.0.0"
BUILD = "2026-12-14"

AUTHOR = [
    ("姓名", "王润东"),
    ("班级", "智能软件工程1班"),
    ("课程", "数据库系统实验"),
    ("指导教师", "杨厚群"),
    ("院系", "海南大学计算机科学与技术学院"),
]

ENV = [
    ("开发工具", "Visual Studio 2022（Windows 窗体设计器 / 数据集设计器）"),
    ("系统类型", "桌面数据库应用系统（C/S 两层架构）"),
    ("界面框架", "窗体 + 菜单栏 + 工具栏 + 表格控件"),
    ("数据库", "MySQL 8.4.13　127.0.0.1:3306"),
    ("数据库名", "fitness_club（6 张数据表）"),
    ("数据访问", "控件数据源绑定 + 参数化 SQL"),
]

MODULES = [
    ("会员管理", "会员信息 · 修改 · 删除 · 查询"),
    ("会员卡管理", "发放 · 续费 · 挂失 · 禁用 · 退卡"),
    ("消费管理", "存款登记 · 消费扣款 · 余额查询"),
    ("查询统计", "会员查询 · 消费明细 · 统计报表"),
    ("系统管理", "用户登录 · 用户管理 · 权限设置"),
]


class AboutPage(BasePage):
    key = "about"
    title = "版权信息"
    subtitle = "系统版本、开发者信息与使用声明"

    def build(self):
        b = self.body
        b.columnconfigure(0, weight=0, minsize=320)
        b.columnconfigure(1, weight=1)
        b.rowconfigure(0, weight=1)
        self._identity(b)
        self._details(b)
        self._copyright(b)

    # ------------------------------------------------------------ 左：标识
    def _identity(self, parent):
        card = ui.Card(parent, padding=T.S5)
        card.grid(row=0, column=0, sticky="nsew", padx=(0, T.S4))
        c = card.content

        canvas = tk.Canvas(c, width=88, height=88, bg=T.SURFACE,
                           highlightthickness=0, bd=0)
        canvas.pack(pady=(T.S2, T.S3))
        self._draw_logo(canvas)

        ui.label(c, APP_NAME, 17, bold=True, bg=T.SURFACE).pack()
        ui.label(c, APP_EN, 10, fg=T.LABEL_3, bg=T.SURFACE,
                 wraplength=268, justify="center").pack(pady=(2, T.S3))
        ui.label(c, "版本 %s" % VERSION, T.S_BODY, fg=T.LABEL,
                 bg=T.SURFACE).pack()
        ui.label(c, "构建日期 %s" % BUILD, T.S_CAPTION, fg=T.LABEL_3,
                 bg=T.SURFACE).pack(pady=(1, T.S4))

        ui.hairline(c, fill="x")
        stats = tk.Frame(c, bg=T.SURFACE)
        stats.pack(fill="x", pady=T.S3)
        for i, (value, text) in enumerate([("6", "数据表"), ("5", "模块"),
                                           ("8", "窗体")]):
            box = tk.Frame(stats, bg=T.SURFACE)
            box.pack(side="left", expand=True)
            ui.label(box, value, 17, bold=True, bg=T.SURFACE).pack()
            ui.label(box, text, T.S_CAPTION, fg=T.LABEL_3,
                     bg=T.SURFACE).pack()
        ui.label(c, "实验 15 课程作业成果\n仅供教学演示使用", T.S_CAPTION,
                 fg=T.LABEL_3, bg=T.SURFACE, justify="center").pack(
            side="bottom", pady=(T.S3, 0))

    def _draw_logo(self, canvas):
        """系统标识：同心圆 + FC，单色系，避免装饰性渐变。"""
        canvas.create_oval(2, 2, 86, 86, fill="#eaf2fb", outline="")
        canvas.create_oval(16, 16, 72, 72, fill=T.ACCENT, outline="")
        canvas.create_text(44, 38, text="FC", font=T.F(20, "bold"),
                           fill="#ffffff")
        canvas.create_text(44, 56, text="CLUB", font=T.F(8, "bold"),
                           fill="#cfe3f7")

    # ------------------------------------------------------------ 右：信息
    def _details(self, parent):
        wrap = tk.Frame(parent, bg=T.BG)
        wrap.grid(row=0, column=1, sticky="nsew")
        wrap.columnconfigure(0, weight=1)
        wrap.rowconfigure(0, weight=3)
        wrap.rowconfigure(1, weight=4)

        c1 = ui.Card(wrap, padding=T.S4)
        c1.grid(row=0, column=0, sticky="nsew", pady=(0, T.S3))
        ui.section_title(c1.content, "开发者信息",
                         bg=T.SURFACE).pack(anchor="w", pady=(0, T.S2))
        grid = tk.Frame(c1.content, bg=T.SURFACE)
        grid.pack(fill="both", expand=True)
        grid.columnconfigure(1, weight=1)
        grid.columnconfigure(3, weight=1)
        for i, (k, v) in enumerate(AUTHOR):
            r, col = divmod(i, 2)
            tk.Label(grid, text=k, font=T.F(T.S_CAPTION), fg=T.LABEL_3,
                     bg=T.SURFACE, anchor="e", width=7).grid(
                row=r, column=col * 2, sticky="e", padx=(0, T.S2),
                pady=3 if r else 3)
            tk.Label(grid, text=v, font=T.F(T.S_BODY), fg=T.LABEL,
                     bg=T.SURFACE, anchor="w").grid(
                row=r, column=col * 2 + 1, sticky="w", padx=(0, T.S4))

        c2 = ui.Card(wrap, padding=T.S4)
        c2.grid(row=1, column=0, sticky="nsew")
        ui.section_title(c2.content, "运行环境",
                         bg=T.SURFACE).pack(anchor="w", pady=(0, T.S2))
        env = tk.Frame(c2.content, bg=T.SURFACE)
        env.pack(fill="x")
        env.columnconfigure(1, weight=1)
        for i, (k, v) in enumerate(ENV):
            tk.Label(env, text=k, font=T.F(T.S_CAPTION), fg=T.LABEL_3,
                     bg=T.SURFACE, anchor="e", width=8).grid(
                row=i, column=0, sticky="e", padx=(0, T.S2), pady=2)
            tk.Label(env, text=v, font=T.F(T.S_BODY), fg=T.LABEL,
                     bg=T.SURFACE, anchor="w").grid(row=i, column=1,
                                                    sticky="w", pady=2)
        mods = tk.Frame(c2.content, bg=T.SURFACE)
        mods.pack(fill="x", pady=(T.S2, 0))
        ui.label(mods, "　".join("%s（%s）" % (n, d) for n, d in MODULES),
                 T.S_CAPTION, fg=T.LABEL_3, bg=T.SURFACE, justify="left",
                 anchor="w", wraplength=760).pack(fill="x")

    # ------------------------------------------------------------ 底部声明
    def _copyright(self, parent):
        bar = tk.Frame(parent, bg=T.BG)
        bar.grid(row=1, column=0, columnspan=2, sticky="we", pady=(T.S3, 0))
        text = ("© 2026 王润东· 海南大学计算机科学与技术学院　"
                "本软件为《数据库系统实验》实验 15 成果，用于演示数据库应用系统的"
                "基本框架、窗体页面设计、控件数据源绑定与查询/更新/删除功能。"
                "系统内会员资料均为模拟数据。")
        tk.Label(bar, text=text, font=T.F(T.S_CAPTION), fg=T.LABEL_3, bg=T.BG,
                 justify="left", anchor="w", wraplength=930).pack(fill="x")
