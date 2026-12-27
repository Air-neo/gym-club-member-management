# -*- coding: utf-8 -*-
"""应用程序主框架：菜单栏、工具栏、功能导航与多页面内容区。

相当于 Visual Studio 中新建的 MDI 主窗体，各功能页作为子窗体加载。
导航集中在左侧边栏与菜单栏（HIG：菜单栏必须覆盖全部命令，
侧边栏负责模块切换，避免工具条与侧边栏重复罗列同一批入口）。
"""
import tkinter as tk
from tkinter import ttk

from . import theme as T
from . import ui
from .db import DBError
from .pages import PAGES
from .permissions import can_open, ROLE_NAMES

# 左侧导航：模块 -> 子功能（与实验 14 的系统功能模块图一致）
NAV = [
    ("home", "首页", []),
    ("member", "会员管理", [("会员信息", "info"), ("会员修改", "edit"),
                        ("会员删除", "del"), ("会员查询", "query")]),
    ("card", "会员卡管理", [("会员卡发放", "new"), ("会员卡续费", "renew"),
                        ("会员卡挂失", "ban"), ("会员卡禁用", "unban")]),
    ("consume", "消费管理", [("存款登记", "deposit"), ("消费登记", "consume"),
                         ("余额查询", "balance")]),
    ("query", "查询统计", [("会员查询", "member"), ("消费明细", "detail"),
                       ("统计报表", "report")]),
    ("system", "系统管理", [("用户管理", "users"), ("权限设置", "perm")]),
    ("about", "版权信息", []),
]

MENUS = [
    ("文件", [("重新连接数据库", "cmd:reconnect"),
            ("数据库连接设置…", "cmd:dbconfig"), (None, None),
            ("关闭系统", "cmd:quit")]),
    ("编辑", [("刷新当前页", "cmd:refresh"), (None, None),
            ("复制查询结果", "cmd:noop")]),
    ("数据", [("会员信息管理", "nav:member"), ("会员卡管理", "nav:card"),
            (None, None), ("存款登记", "nav:consume:deposit"),
            ("消费登记", "nav:consume:consume"), ("余额查询", "nav:consume:balance")]),
    ("视图", [("首页", "nav:home"), (None, None),
            ("会员查询", "nav:query:member"), ("消费明细", "nav:query:detail"),
            ("统计报表", "nav:query:report"), (None, None),
            ("功能导航", "cmd:toggle-sidebar")]),
    ("系统", [("用户管理", "nav:system:users"), ("权限设置", "nav:system:perm")]),
    ("帮助", [("使用说明", "cmd:help"), ("版权信息", "nav:about")]),
]


class MainWindow(tk.Frame):
    def __init__(self, master, app, user):
        super().__init__(master, bg=T.BG)
        self.app = app
        self.user = user
        self.level = int(user.get("level", 1))
        self.db = app.db
        self.pages = {}
        self.current = None
        self._current_action = None
        self._nav_map = {}
        self._syncing = False
        self.pack(fill="both", expand=True)
        self._build()
        self._bind_shortcuts()

    # ------------------------------------------------------------------ 构建
    def _build(self):
        self.menu = ui.MenuStrip(self, MENUS, self.on_menu)
        self.menu.pack(fill="x")

        tb = ui.ToolBar(self)
        tb.pack(fill="x")
        ui.ActionButton(tb.inner, "刷新", self.on_refresh).pack(
            side="left", padx=(0, T.S2))
        ui.ActionButton(tb.inner, "重新连接", self.do_reconnect).pack(
            side="left")
        tb.sep()
        ui.ActionButton(tb.inner, "使用说明", self.show_help).pack(side="left")

        chip = tk.Frame(tb.right, bg=T.SURFACE_3)
        chip.pack(side="right", pady=1)
        tk.Label(chip, text="%s · %s" % (self.user.get("name", "-"),
                                         self.user.get("role", "-")),
                 font=T.F(T.S_CAPTION), fg=T.LABEL_2, bg=T.SURFACE_3,
                 padx=10, pady=4).pack()

        # 状态栏（先置于底部）
        self.status = ui.StatusBar(self)
        self.status.pack(side="bottom", fill="x")

        mid = tk.Frame(self, bg=T.BG)
        mid.pack(fill="both", expand=True)
        self._build_sidebar(mid)
        self.content = tk.Frame(mid, bg=T.BG)
        self.content.pack(side="left", fill="both", expand=True)

        self.status.set_user("用户：%s（%s）" % (self.user.get("name", "-"),
                                              self.user.get("role", "-")))
        self.refresh_status()

    def _build_sidebar(self, parent):
        self.side = tk.Frame(parent, bg=T.BG, width=232)
        self.side.pack(side="left", fill="y")
        self.side.pack_propagate(False)
        tk.Frame(self.side, bg=T.HAIRLINE, width=1).pack(side="right", fill="y")

        head = tk.Frame(self.side, bg=T.BG)
        head.pack(fill="x", padx=T.S4, pady=(T.S4, T.S2))
        tk.Label(head, text="功能导航", font=T.F(T.S_CAPTION, "bold"),
                 fg=T.LABEL_3, bg=T.BG, anchor="w").pack(side="left")

        self.tree = ttk.Treeview(self.side, show="tree", style="Treeview.Side",
                                 selectmode="browse")
        self.tree.pack(fill="both", expand=True, padx=(T.S2, T.S1), pady=(0, T.S2))
        self.tree.tag_configure("parent", font=T.F(T.S_BODY))
        self.tree.tag_configure("child", font=T.F(T.S_BODY))
        self.tree.tag_configure("locked", foreground=T.LABEL_3)

        for key, title, children in NAV:
            parent_id = "p_" + key
            allowed = can_open(key, self.level)
            tag = "parent" if allowed else "locked"
            self.tree.insert("", "end", iid=parent_id, text=" " + title,
                             open=False, tags=(tag,))
            self._nav_map[parent_id] = (key, None)
            for text, action in children:
                cid = "c_%s_%s" % (key, action)
                self.tree.insert(parent_id, "end", iid=cid,
                                 text="   " + text,
                                 tags=("child" if allowed else "locked",))
                self._nav_map[cid] = (key, action)

        self.tree.bind("<<TreeviewSelect>>", self._on_tree_select)
        self.tree.bind("<Double-1>", self._on_tree_select)

        foot = tk.Frame(self.side, bg=T.BG)
        foot.pack(fill="x", side="bottom", padx=T.S4, pady=(0, T.S3))
        info = self.db.info()
        tk.Label(foot, text="%s · %s:%s" % (info["database"], info["host"],
                                            info["port"]),
                 font=T.F(T.S_CAPTION), fg=T.LABEL_3, bg=T.BG,
                 anchor="w").pack(fill="x")

    def _bind_shortcuts(self):
        root = self.app.root
        root.bind("<Command-r>", lambda e: self.on_refresh())
        root.bind("<Command-R>", lambda e: self.on_refresh())
        for i, (key, _t, _c) in enumerate(NAV, start=1):
            root.bind("<Command-Key-%d>" % i,
                      lambda e, k=key: self.navigate(k))

    # ------------------------------------------------------------------ 导航
    def _on_tree_select(self, event=None):
        if self._syncing:
            return
        sel = self.tree.selection()
        if not sel:
            return
        key, action = self._nav_map.get(sel[0], (None, None))
        if not key:
            return
        if key == self.current and action == self._current_action:
            return
        self.navigate(key, action)

    def navigate(self, key, action=None):
        if key not in PAGES:
            return
        if not can_open(key, self.level):
            ui.message(self.app.root,
                       "权限等级 %d（%s）无法访问该模块，请联系管理员调整权限。"
                       % (self.level, ROLE_NAMES.get(self.level, "未知")),
                       title="权限不足", kind="warn")
            return
        if key not in self.pages:
            self.pages[key] = PAGES[key](self.content, self.app)
        for page in self.pages.values():
            page.pack_forget()
        page = self.pages[key]
        page.pack(fill="both", expand=True)
        self.current = key
        self._current_action = action
        try:
            page.on_show()
        except DBError as exc:
            ui.message(self.app.root, str(exc), "数据加载失败", "error")
        if action and hasattr(page, "focus_action"):
            page.focus_action(action)
        self._sync_tree(key, action)

    def _sync_tree(self, key, action=None):
        self._syncing = True
        try:
            target = "p_" + key
            if action:
                cid = "c_%s_%s" % (key, action)
                if self.tree.exists(cid):
                    target = cid
            for k, _title, _children in NAV:
                pid = "p_" + k
                if self.tree.exists(pid):
                    self.tree.item(pid, open=(k == key))
            if self.tree.selection() != (target,):
                self.tree.selection_set(target)
            self.tree.focus(target)
            self.tree.see(target)
        finally:
            # 选择事件在事件循环中异步派发，延迟一帧再解除同步标记
            self.after_idle(self._release_sync)

    def _release_sync(self):
        self._syncing = False

    def on_refresh(self):
        if self.current and self.current in self.pages:
            self.pages[self.current].on_show()
            self.refresh_status()
            self.status.set_msg("已刷新当前页面数据")

    def toggle_sidebar(self):
        if self.side.winfo_ismapped():
            self.side.pack_forget()
        else:
            self.side.pack(side="left", fill="y", before=self.content)

    # -------------------------------------------------------------- 菜单命令
    def on_menu(self, cmd):
        if cmd == "cmd:reconnect":
            self.do_reconnect()
        elif cmd == "cmd:quit":
            self.app.quit()
        elif cmd == "cmd:refresh":
            self.on_refresh()
        elif cmd == "cmd:dbconfig":
            self.do_db_config()
        elif cmd == "cmd:toggle-sidebar":
            self.toggle_sidebar()
        elif cmd == "cmd:help":
            self.show_help()
        elif cmd.startswith("nav:"):
            parts = cmd.split(":")
            self.navigate(parts[1], parts[2] if len(parts) > 2 else None)

    def show_help(self):
        ui.message(self.app.root,
                   "1. 左侧「功能导航」按模块切换页面，菜单栏覆盖全部命令；\n"
                   "2. 各页表格控件已绑定数据源，选中记录后可执行新增、修改、删除；\n"
                   "3. 消费登记会同时扣减卡内余额并写入消费流水，两者在同一事务中；\n"
                   "4. 余额不足、卡状态异常、外键被引用等情况会被拦截并给出原因；\n"
                   "5. 快捷操作：⌘R 刷新当前页，⌘1–⌘7 切换模块。",
                   title="使用说明", kind="info")

    def do_reconnect(self):
        try:
            self.db.reconnect()
            info = self.db.info()
            self.status.set_conn("已连接 %s@%s" % (info["database"], info["host"]))
            self.toast("已重新连接 %s@%s" % (info["database"], info["host"]))
            self.on_refresh()
        except DBError as exc:
            self.status.set_conn("连接失败", ok=False)
            ui.message(self.app.root, str(exc), "连接失败", "error")

    def do_db_config(self):
        from .db import load_config, set_config
        cfg = load_config()
        values = {"host": cfg["host"], "port": str(cfg["port"]),
                  "user": cfg["user"], "password": cfg["password"],
                  "database": cfg["database"]}
        data = ui.form_dialog(
            self.app.root, "数据库连接",
            [("host", "服务器地址", "text"), ("port", "端口", "text"),
             ("user", "用户名", "text"), ("password", "口令", "password"),
             ("database", "数据库名", "text")],
            values=values, ok_text="测试并保存",
            intro="修改后立即生效，并写入 config.json 供下次启动使用。")
        if not data:
            return
        try:
            new_cfg = dict(cfg)
            new_cfg.update(data)
            new_cfg["port"] = int(data["port"])
        except ValueError:
            ui.message(self.app.root, "端口号必须为数字。", "参数错误", "warn")
            return
        try:
            set_config(new_cfg)
        except DBError as exc:
            ui.message(self.app.root, "连接失败，配置未保存。\n%s" % exc,
                       "连接失败", "error")
            return
        info = self.db.info()
        self.status.set_conn("已连接 %s@%s" % (info["database"], info["host"]))
        self.toast("已切换到 %s@%s" % (info["database"], info["host"]))
        self.on_refresh()

    # ------------------------------------------------------------------ 状态
    def toast(self, text, kind="success"):
        ui.toast(self.app.root, text, kind)

    def refresh_status(self):
        try:
            counts = self.db.table_counts()
            self.status.set_conn("%s@%s　%d 位会员 / %d 张卡"
                                 % (self.db.config["database"],
                                    self.db.config["host"],
                                    counts.get("MEMBER", 0),
                                    counts.get("CARD", 0)))
        except DBError:
            self.status.set_conn("连接异常", ok=False)
