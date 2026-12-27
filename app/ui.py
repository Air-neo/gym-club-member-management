# -*- coding: utf-8 -*-
"""
控件库
--------------------------------------------------------------------------
按 Apple HIG 的控件规范实现常用控件：大标题页眉、菜单栏、工具栏、状态栏、
圆角卡片、圆角按钮、分段控件、数据表格、Sheet 式对话框与轻提示。

设计约定：
* 控件高度统一 30pt（macOS 控件默认 28、最小 20，见 accessibility.md › Mobility）
* 圆角 7（控件）/ 10（卡片）/ 14（Sheet）
* 一个颜色一种含义：蓝色 = 可操作，红色 = 破坏性，绿色 = 正常，橙色 = 警示
* 反馈尽量留在界面里（轻提示），只有错误与破坏性确认才用模态（feedback.md）
"""
import tkinter as tk
import tkinter.font as tkfont
from tkinter import ttk

from . import theme as T


# ------------------------------------------------------------------ 基础工具
def label(parent, text="", size=T.S_BODY, bold=False, fg=None, bg=None, **kw):
    weight = "bold" if bold else "normal"
    return tk.Label(parent, text=text, font=T.F(size, weight),
                    fg=fg or T.LABEL, bg=bg or _bg(parent), **kw)


def _bg(widget):
    try:
        return widget.cget("bg")
    except Exception:
        return T.BG


def money(value, dash="0.00"):
    """金额格式化：1234.5 -> 1,234.50"""
    try:
        return "{:,.2f}".format(float(value))
    except (TypeError, ValueError):
        return dash


def round_rect(canvas, x1, y1, x2, y2, r, **kw):
    """在画布上绘制圆角矩形。"""
    r = max(0, min(r, (x2 - x1) / 2, (y2 - y1) / 2))
    points = [
        x1 + r, y1, x2 - r, y1, x2 - r, y1, x2, y1, x2, y1 + r,
        x2, y1 + r, x2, y2 - r, x2, y2 - r, x2, y2, x2 - r, y2,
        x2 - r, y2, x1 + r, y2, x1 + r, y2, x1, y2, x1, y2 - r,
        x1, y2 - r, x1, y1 + r, x1, y1 + r, x1, y1, x1 + r, y1,
    ]
    return canvas.create_polygon(points, smooth=True, **kw)


def hairline(parent, color=None, **pack_kw):
    """1px 分隔线。"""
    f = tk.Frame(parent, bg=color or T.HAIRLINE, height=1,
                 highlightthickness=0, bd=0)
    if pack_kw:
        f.pack(**pack_kw)
    return f


# --------------------------------------------------------------- 页眉（大标题）
class PageHeader(tk.Frame):
    """页面大标题区：标题 22pt bold + 说明 13pt secondary，底部 1px 分隔线。"""

    def __init__(self, parent, title, subtitle="", right=""):
        super().__init__(parent, bg=T.BG)
        wrap = tk.Frame(self, bg=T.BG)
        wrap.pack(fill="x", padx=T.MARGIN, pady=(T.S4, T.S2))
        left = tk.Frame(wrap, bg=T.BG)
        left.pack(side="left", anchor="s")
        self.lbl_title = tk.Label(left, text=title, font=T.F(T.S_TITLE, "bold"),
                                  fg=T.LABEL, bg=T.BG, anchor="w")
        self.lbl_title.pack(anchor="w")
        self.lbl_sub = tk.Label(left, text=subtitle, font=T.F(T.S_BODY),
                                fg=T.LABEL_2, bg=T.BG, anchor="w")
        self.lbl_sub.pack(anchor="w", pady=(2, 0))
        self.right = tk.Label(wrap, text=right, font=T.F(T.S_CAPTION),
                              fg=T.LABEL_3, bg=T.BG, anchor="e", justify="right")
        self.right.pack(side="right", anchor="s", pady=(0, 3))
        hairline(self, fill="x")

    def set_right(self, text):
        self.right.config(text=text)


# 兼容旧调用
HeaderBand = PageHeader


# --------------------------------------------------------------- 菜单栏
class MenuStrip(tk.Frame):
    """窗口内菜单栏：13pt 文本、悬停高亮、白色圆角下拉面板。"""

    def __init__(self, parent, menus, on_command):
        super().__init__(parent, bg=T.SURFACE_2, height=30)
        self.pack_propagate(False)
        self.on_command = on_command
        self.items = []
        self._dd = None
        self._active = None
        self.root = parent.winfo_toplevel()
        for title, entries in menus:
            lbl = tk.Label(self, text=title, font=T.F(T.S_BODY), fg=T.LABEL,
                           bg=T.SURFACE_2, padx=10, pady=3, cursor="hand2")
            lbl.pack(side="left", padx=(6 if not self.items else 2, 0), pady=4)
            lbl.bind("<Button-1>", lambda e, t=title: self.toggle(t))
            lbl.bind("<Enter>", lambda e, l=lbl: self._hover(l, True))
            lbl.bind("<Leave>", lambda e, l=lbl: self._hover(l, False))
            self.items.append((title, entries, lbl))
        self.root.bind("<Button-1>", self._on_root_click, add="+")

    def _hover(self, lbl, on):
        if self._dd is None and self._active != lbl:
            lbl.config(bg=T.SURFACE_3 if on else T.SURFACE_2)

    def _find(self, title):
        for t, entries, lbl in self.items:
            if t == title:
                return entries, lbl
        return None, None

    def toggle(self, title):
        entries, lbl = self._find(title)
        if entries is None:
            return
        if self._dd is not None and self._active is lbl:
            self.close()
            return
        self.close()
        self._active = lbl
        lbl.config(bg=T.SURFACE_3)

        panel = tk.Frame(self.root, bg=T.SURFACE_2)
        self._panel = panel
        f = tkfont.Font(font=T.F(T.S_BODY))
        text_w = max([f.measure(t or "") for t, _ in entries] + [60])
        width = text_w + 46
        body = tk.Frame(panel, bg=T.SURFACE, highlightthickness=1,
                        highlightbackground=T.BORDER)
        body.pack(fill="both", expand=True, padx=3, pady=3)
        for text, cmd in entries:
            if cmd is None:
                tk.Frame(body, bg=T.HAIRLINE, height=1).pack(fill="x",
                                                             padx=8, pady=4)
                continue
            row = tk.Label(body, text=text, font=T.F(T.S_BODY), fg=T.LABEL,
                           bg=T.SURFACE, anchor="w", padx=12, pady=5,
                           cursor="hand2")
            row.pack(fill="x", padx=3)
            row.bind("<Enter>", lambda e, r=row: r.config(bg=T.ACCENT_TINT))
            row.bind("<Leave>", lambda e, r=row: r.config(bg=T.SURFACE))
            row.bind("<Button-1>", lambda e, c=cmd: self._fire(c))
        x = lbl.winfo_rootx() - self.root.winfo_rootx() - 3
        y = self.winfo_rooty() - self.root.winfo_rooty() + self.winfo_height()
        panel.place(x=x, y=y, width=width)
        panel.lift()
        self._dd = panel

    def _fire(self, cmd):
        self.close()
        if self.on_command:
            self.on_command(cmd)

    def close(self):
        if self._dd is not None:
            self._dd.destroy()
            self._dd = None
        if self._active is not None:
            self._active.config(bg=T.SURFACE_2)
            self._active = None

    def _on_root_click(self, event):
        if self._dd is None:
            return
        w = self._dd.winfo_containing(event.x_root, event.y_root)
        node = w
        while node is not None:
            if node is self._dd or node is self._active:
                return
            node = getattr(node, "master", None)
        self.close()


# --------------------------------------------------------------- 工具栏
class ToolBar(tk.Frame):
    """工具条：承载导航与常用操作。"""

    def __init__(self, parent):
        super().__init__(parent, bg=T.SURFACE_2, height=52)
        self.pack_propagate(False)
        hairline(self, fill="x", side="bottom")
        self.inner = tk.Frame(self, bg=T.SURFACE_2)
        self.inner.pack(side="left", fill="y", padx=T.S3, pady=11)
        self.right = tk.Frame(self, bg=T.SURFACE_2)
        self.right.pack(side="right", fill="y", padx=T.S4, pady=11)

    def sep(self):
        tk.Frame(self.inner, bg=T.HAIRLINE, width=1, height=22).pack(
            side="left", fill="y", padx=T.S2, pady=2)


# --------------------------------------------------------------- 状态栏
class StatusBar(tk.Frame):
    """状态栏：左侧提示、右侧连接状态与用户，11pt 次级文字。"""

    def __init__(self, parent):
        super().__init__(parent, bg=T.SURFACE_2, height=28)
        self.pack_propagate(False)
        hairline(self, fill="x", side="top")
        self.lbl_msg = tk.Label(self, text="就绪", font=T.F(T.S_CAPTION),
                                fg=T.LABEL_2, bg=T.SURFACE_2, anchor="w")
        self.lbl_msg.pack(side="left", padx=T.S4)
        self.lbl_conn = tk.Label(self, text="未连接", font=T.F(T.S_CAPTION),
                                 fg=T.RED, bg=T.SURFACE_2, anchor="e")
        self.lbl_conn.pack(side="right", padx=T.S4)
        self.lbl_user = tk.Label(self, text="", font=T.F(T.S_CAPTION),
                                 fg=T.LABEL_2, bg=T.SURFACE_2, anchor="e")
        self.lbl_user.pack(side="right", padx=T.S2)

    def set_conn(self, text, ok=True):
        self.lbl_conn.config(text=("● " if ok else "▲ ") + text,
                             fg=T.GREEN if ok else T.RED)

    def set_user(self, text):
        self.lbl_user.config(text=text)

    def set_msg(self, text):
        self.lbl_msg.config(text=text)


# --------------------------------------------------------------- 卡片
class Card(tk.Frame):
    """
    圆角卡片：画布绘制圆角背景，内容放在 card.content 中。
    卡片按父容器分配的空间铺满（grid sticky="nsew"）。
    """

    def __init__(self, parent, padding=T.S4, radius=T.RADIUS,
                 fill=T.SURFACE, outline=T.HAIRLINE):
        bg = _bg(parent)
        super().__init__(parent, bg=bg)
        self.padding, self.radius = padding, radius
        self.fill, self.outline = fill, outline
        self.canvas = tk.Canvas(self, bg=bg, highlightthickness=0, bd=0,
                                width=1, height=1)
        self.canvas.pack(fill="both", expand=True)
        self.content = tk.Frame(self.canvas, bg=fill)
        self._win = self.canvas.create_window(padding, padding,
                                              window=self.content, anchor="nw")
        self.bind("<Configure>", self._layout)

    def _layout(self, _e=None):
        w, h = self.winfo_width(), self.winfo_height()
        if w <= 2 or h <= 2:
            return
        self.canvas.delete("shape")
        round_rect(self.canvas, 0.5, 0.5, w - 0.5, h - 0.5, self.radius,
                   fill=self.fill, outline=self.outline, tags="shape")
        self.canvas.tag_lower("shape")
        self.canvas.coords(self._win, self.padding, self.padding)
        self.canvas.itemconfigure(self._win, width=max(1, w - 2 * self.padding),
                                  height=max(1, h - 2 * self.padding))

    # 兼容旧写法 card.border_frame.grid(...)
    @property
    def border_frame(self):
        return self


def card(parent, padding=T.S4, **kw):
    return Card(parent, padding=padding, **kw)


# --------------------------------------------------------------- 按钮
class ActionButton(tk.Canvas):
    """
    圆角按钮。kind:
      primary     蓝色实心，用于页面主操作（每个区域最多一个）
      secondary   白底描边，常规操作
      quiet       无描边文字按钮，用于低频操作
      destructive 白底红字，破坏性操作
    """

    KINDS = {
        "primary": (T.ACCENT_FILL, "#ffffff", ""),
        "accent": (T.ACCENT_FILL, "#ffffff", ""),
        "secondary": (T.SURFACE, T.LABEL, T.BORDER),
        "quiet": (None, T.ACCENT_TEXT, ""),
        "destructive": (T.SURFACE, T.RED, T.BORDER),
    }

    def __init__(self, parent, text, command, kind="secondary", width=None,
                 height=T.CONTROL_H, padx=14, size=T.S_BODY):
        if kind == "accent":
            kind = "primary"
        self.bg = _bg(parent)
        fill, fg, outline = self.KINDS.get(kind, self.KINDS["secondary"])
        self.fill = fill or self.bg
        self.fg, self.outline, self.kind = fg, outline, kind
        self.font = T.F(size, "bold" if kind == "primary" else "normal")
        f = tkfont.Font(font=self.font)
        w = width or max(72, f.measure(text) + padx * 2)
        super().__init__(parent, width=w, height=height, bg=self.bg,
                         highlightthickness=0, bd=0, cursor="hand2",
                         takefocus=1)
        self.w, self.h = w, height
        self._focused = False
        self._text = text
        self.command = command
        self._enabled = True
        self._hover = False
        self._pressed = False
        self._draw()
        self.bind("<Enter>", self._on_enter)
        self.bind("<Leave>", self._on_leave)
        self.bind("<ButtonPress-1>", self._on_press)
        self.bind("<ButtonRelease-1>", self._on_release)
        self.bind("<FocusIn>", self._on_focus_in)
        self.bind("<FocusOut>", self._on_focus_out)
        self.bind("<Return>", lambda e: self.command() if self._enabled else None)
        self.bind("<space>", lambda e: self.command() if self._enabled else None)

    # ------------------------------------------------------------- 绘制
    def _draw(self):
        self.delete("all")
        if not self._enabled:
            fill, fg, outline = T.SURFACE_3, T.LABEL_3, T.SURFACE_3
        else:
            fill, fg, outline = self.fill, self.fg, self.outline
            if self._hover:
                if self.kind == "primary":
                    fill = T.mix(T.ACCENT_FILL, "#ffffff", 0.12)
                elif self.kind == "destructive":
                    fill = T.RED_TINT
                elif self.kind == "quiet":
                    fill = T.ACCENT_TINT
                else:
                    fill = T.SURFACE_3
            if self._pressed:
                fill = T.mix(fill, "#000000", 0.06)
        inset = 0.5 if outline else 0
        if self.kind != "quiet" or not self._enabled:
            round_rect(self, inset, inset, self.w - inset, self.h - inset,
                       T.RADIUS_S, fill=fill,
                       outline=outline or fill)
        else:
            round_rect(self, 0, 0, self.w, self.h, T.RADIUS_S,
                       fill=fill if self._hover else self.bg, outline="")
        if self._focused and self._enabled:
            round_rect(self, 1, 1, self.w - 1, self.h - 1, T.RADIUS_S,
                       outline=T.ACCENT)
        self.create_text(self.w / 2, self.h / 2 + 1, text=self._text,
                         font=self.font, fill=fg)

    # ------------------------------------------------------------- 交互
    def _on_focus_in(self, _e):
        self._focused = True
        self._draw()

    def _on_focus_out(self, _e):
        self._focused = False
        self._draw()

    def _on_enter(self, _e):
        self._hover = True
        self._draw()

    def _on_leave(self, _e):
        self._hover = self._pressed = False
        self._draw()

    def _on_press(self, _e):
        if not self._enabled:
            return
        self._pressed = True
        self._draw()

    def _on_release(self, _e):
        was = self._pressed
        self._pressed = False
        self._draw()
        if was and self._enabled and self.command:
            self.command()

    def set_enabled(self, on):
        self._enabled = bool(on)
        self.configure(cursor="hand2" if on else "arrow")
        self._draw()

    def set_text(self, text):
        self._text = text
        self._draw()


# --------------------------------------------------------------- 分段控件
class SegmentedTabs(tk.Frame):
    """分段控件（segmented control）：替代选项卡，用于同一页面的视图切换。"""

    def __init__(self, parent, items, on_change=None):
        super().__init__(parent, bg=T.BG)
        self.keys = [k for k, _ in items]
        self.titles = dict(items)
        self.on_change = on_change
        self._current = self.keys[0]
        self._frames = {}

        self.bar = tk.Canvas(self, height=34, bg=T.BG, highlightthickness=0,
                             bd=0)
        self.bar.pack(anchor="w")
        self._measure()
        self.bar.bind("<Button-1>", self._click)
        self.bar.bind("<Motion>", self._motion)
        self.bar.bind("<Leave>", lambda e: self._set_hover(-1))

        self.body = tk.Frame(self, bg=T.BG)
        self.body.pack(fill="both", expand=True, pady=(T.S4, 0))
        self._hover = -1
        self._bounds = []
        self._draw()

    def _measure(self):
        f = tkfont.Font(font=T.F(T.S_BODY))
        self._widths = [f.measure(self.titles[k]) + 34 for k in self.keys]
        self.bar.configure(width=sum(self._widths) + 6)

    def _draw(self):
        self.bar.delete("all")
        total = sum(self._widths) + 6
        round_rect(self.bar, 0, 0, total, 32, 9, fill=T.SURFACE_3, outline="")
        x = 3
        self._bounds = []
        for i, key in enumerate(self.keys):
            w = self._widths[i]
            active = key == self._current
            if active:
                round_rect(self.bar, x + 1, 3, x + w - 1, 29, 7,
                           fill=T.SURFACE, outline=T.BORDER)
            elif self._hover == i:
                round_rect(self.bar, x + 1, 3, x + w - 1, 29, 7,
                           fill=T.mix(T.SURFACE_3, "#ffffff", 0.5), outline="")
            self.bar.create_text(x + w / 2, 17, text=self.titles[key],
                                 font=T.F(T.S_BODY, "bold" if active else "normal"),
                                 fill=T.LABEL if active else T.LABEL_2)
            self._bounds.append((x, x + w))
            x += w

    def _index_at(self, x):
        for i, (a, b) in enumerate(self._bounds):
            if a <= x <= b:
                return i
        return -1

    def _motion(self, e):
        i = self._index_at(e.x)
        if i != self._hover:
            self._set_hover(i)

    def _set_hover(self, i):
        self._hover = i
        self.bar.configure(cursor="hand2" if i >= 0 else "arrow")
        self._draw()

    def _click(self, e):
        i = self._index_at(e.x)
        if i >= 0:
            self.select(self.keys[i])

    def add(self, key, title=None):
        frame = tk.Frame(self.body, bg=T.BG)
        self._frames[key] = frame
        if key == self._current:
            frame.pack(fill="both", expand=True)
        return frame

    def select(self, key):
        if key not in self._frames:
            return
        self._current = key
        for k, f in self._frames.items():
            if k == key:
                f.pack(fill="both", expand=True)
            else:
                f.pack_forget()
        self._draw()
        if self.on_change:
            self.on_change(key)

    def current(self):
        return self._current

    def index(self, key):
        return self.keys.index(key)


# --------------------------------------------------------------- 数据表格
class DataGrid(ttk.Frame):
    """
    数据表格：34pt 行高、悬停高亮、选中蓝色浅底、空状态提示。
    点击表头排序，行数据通过 set_rows() 绑定。
    """

    def __init__(self, parent, columns, height=12, on_select=None,
                 on_double=None, show_index=False):
        super().__init__(parent)
        self.columns_def = columns
        self.on_select = on_select
        self.on_double = on_double
        self._rows, self._tags = [], []
        self._sort_col, self._sort_desc = None, False
        self._hover_iid = None
        self.show_index = show_index

        keys = [c["key"] for c in columns]
        self.tree = ttk.Treeview(self, columns=keys, show="headings",
                                 height=height, selectmode="browse")
        for col in columns:
            self.tree.heading(col["key"], text=col["title"],
                              command=lambda k=col["key"]: self._sort_by(k))
            self.tree.column(col["key"], width=col.get("width", 110),
                             minwidth=col.get("minwidth", 60),
                             anchor=col.get("anchor", "w"),
                             stretch=col.get("stretch", False))
        vsb = ttk.Scrollbar(self, orient="vertical", command=self.tree.yview)
        self.tree.configure(yscrollcommand=vsb.set)
        self.tree.grid(row=0, column=0, sticky="nsew")
        vsb.grid(row=0, column=1, sticky="ns", padx=(2, 0))
        self.rowconfigure(0, weight=1)
        self.columnconfigure(0, weight=1)

        self.tree.tag_configure("odd", background=T.SURFACE)
        self.tree.tag_configure("even", background="#fafafc")
        self.tree.tag_configure("hover", background="#eef1f6")
        self.tree.tag_configure("warn", background=T.RED_TINT)
        self.tree.tag_configure("accent", foreground=T.ACCENT_TEXT)
        self.tree.tag_configure("ok", foreground=T.GREEN)
        self.tree.tag_configure("muted", foreground=T.LABEL_2)

        self.empty = tk.Label(self, text="暂无数据", font=T.F(T.S_BODY),
                              fg=T.LABEL_3, bg=T.SURFACE)

        self.tree.bind("<Configure>", self._on_resize)
        self.tree.bind("<<TreeviewSelect>>", self._selected)
        self.tree.bind("<Motion>", self._on_motion)
        self.tree.bind("<Leave>", lambda e: self._clear_hover())
        if on_double:
            self.tree.bind("<Double-1>", lambda e: on_double())

    def _on_resize(self, event):
        if abs(event.width - getattr(self, "_last_w", 0)) > 8:
            self._last_w = event.width
            self._autosize()

    # ---------------------------------------------------------------- 数据
    def set_rows(self, rows, tags=None):
        self._rows = [tuple(r) for r in rows]
        self._tags = tags or []
        self._render()
        self._autosize()
        self.after_idle(self._autosize)

    def _autosize(self):
        """按表头与内容的实际文字宽度设置列宽，避免文字被截断。"""
        avail = self.tree.winfo_width()
        body_f = tkfont.Font(font=T.F(T.S_BODY))
        head_f = tkfont.Font(font=T.F(T.S_CAPTION, "bold"))
        widths = []
        for i, col in enumerate(self.columns_def):
            w = head_f.measure(col["title"])
            for row in self._rows:
                w = max(w, body_f.measure(str(row[i])))
            widths.append(max(col.get("minwidth", 48), w + 18))
        if avail > 80:
            total = sum(widths)
            if avail > total + 2:
                extra = avail - total - 2
                widths = [w + int(extra * w / total) for w in widths]
                # 余数补给最后一列，保证刚好填满
                diff = (avail - 2) - sum(widths)
                if diff > 0:
                    widths[-1] += diff
            elif total > avail:
                # 内容比可视区宽：按比例收缩，保证最后一列仍可见
                scale = (avail - 2) / float(total)
                widths = [max(48, int(w * scale)) for w in widths]
        for col, w in zip(self.columns_def, widths):
            self.tree.column(col["key"], width=w, minwidth=48, stretch=False)

    def _render(self):
        self.tree.delete(*self.tree.get_children())
        self._hover_iid = None
        for i, row in enumerate(self._rows):
            tag = ("even" if i % 2 else "odd",)
            if i < len(self._tags) and self._tags[i]:
                tag = tag + (self._tags[i],)
            self.tree.insert("", "end", iid=str(i), values=row, tags=tag)
        if self._rows:
            self.empty.place_forget()
        else:
            self.empty.place(relx=0.5, rely=0.5, anchor="center")

    def _sort_by(self, key):
        idx = [c["key"] for c in self.columns_def].index(key)
        if self._sort_col == key:
            self._sort_desc = not self._sort_desc
        else:
            self._sort_col, self._sort_desc = key, False
        try:
            self._rows.sort(key=lambda r: (float(r[idx])
                                           if r[idx] not in (None, "") else -1),
                            reverse=self._sort_desc)
        except (ValueError, TypeError):
            self._rows.sort(key=lambda r: str(r[idx] or ""),
                            reverse=self._sort_desc)
        tags = self._tags
        if self._sort_col:
            order = sorted(range(len(tags)), key=lambda i: str(self._rows[i]))
        self._render()

    # ---------------------------------------------------------------- 悬停
    def _on_motion(self, event):
        iid = self.tree.identify_row(event.y)
        if iid == self._hover_iid:
            return
        self._clear_hover()
        if iid:
            self._hover_iid = iid
            base = tuple(self.tree.item(iid, "tags"))
            self.tree.item(iid, tags=base + ("hover",))

    def _clear_hover(self):
        if self._hover_iid and self.tree.exists(self._hover_iid):
            tags = tuple(t for t in self.tree.item(self._hover_iid, "tags")
                         if t != "hover")
            self.tree.item(self._hover_iid, tags=tags)
        self._hover_iid = None

    # ---------------------------------------------------------------- 选择
    def selected_index(self):
        sel = self.tree.selection()
        return int(sel[0]) if sel else None

    def selected_row(self):
        i = self.selected_index()
        return None if i is None else self._rows[i]

    def select_index(self, index):
        iid = str(index)
        if self.tree.exists(iid):
            self.tree.selection_set(iid)
            self.tree.focus(iid)
            self.tree.see(iid)

    def select_first(self):
        if self._rows:
            self.select_index(0)

    def clear_selection(self):
        self.tree.selection_remove(*self.tree.selection())

    def _selected(self, event=None):
        if self.on_select:
            self.on_select()

    def count(self):
        return len(self._rows)

    def rows(self):
        return self._rows

    def set_empty_text(self, text):
        self.empty.config(text=text)
        if not self._rows:
            self.empty.place(relx=0.5, rely=0.5, anchor="center")


# --------------------------------------------------------------- 指标卡
class KpiCard(Card):
    """指标卡：小标题 + 大数字 + 说明，不使用装饰色条。"""

    def __init__(self, parent, title, value, unit="", hint="", color=None):
        super().__init__(parent, padding=T.S5)
        c = self.content
        tk.Label(c, text=title, font=T.F(T.S_LABEL), fg=T.LABEL_2, bg=T.SURFACE,
                 anchor="w").pack(fill="x")
        row = tk.Frame(c, bg=T.SURFACE)
        row.pack(fill="x", pady=(T.S1, 0))
        self.lbl_value = tk.Label(row, text=value, font=T.F(26, "bold"),
                                  fg=T.LABEL, bg=T.SURFACE, anchor="w")
        self.lbl_value.pack(side="left")
        if unit:
            tk.Label(row, text=" " + unit, font=T.F(T.S_BODY), fg=T.LABEL_2,
                     bg=T.SURFACE).pack(side="left", pady=(9, 0))
        self.lbl_hint = tk.Label(c, text=hint, font=T.F(T.S_CAPTION),
                                 fg=T.LABEL_3, bg=T.SURFACE, anchor="w")
        self.lbl_hint.pack(fill="x", pady=(T.S1, 0))

    def set(self, value, hint=None):
        self.lbl_value.config(text=value)
        if hint is not None:
            self.lbl_hint.config(text=hint)


# --------------------------------------------------------------- 轻提示
_toast_holder = {}


def toast(root, text, kind="success", ms=2400):
    """
    界面内轻提示（不打断操作）。成功操作不再弹出模态框，
    符合 feedback.md「反馈出现在界面中，而不是 alert 里」。
    """
    old = _toast_holder.get("w")
    if old is not None:
        try:
            old.destroy()
        except Exception:
            pass
    color = {"success": "#1d1d1f", "info": "#1d1d1f", "warn": T.ORANGE,
             "error": T.RED}.get(kind, "#1d1d1f")
    f = tkfont.Font(font=T.F(T.S_BODY))
    w = min(max(f.measure(text) + 56, 220), 620)
    h = 38
    c = tk.Canvas(root, width=w, height=h, bg=T.BG, highlightthickness=0, bd=0)
    round_rect(c, 0, 0, w, h, 12, fill=color, outline="")
    c.create_text(20, h / 2, text="✓" if kind == "success" else "!",
                  font=T.F(T.S_BODY, "bold"), fill="#ffffff", anchor="w")
    c.create_text(44, h / 2, text=text, font=T.F(T.S_BODY), fill="#ffffff",
                  anchor="w")
    c.place(relx=0.5, rely=1.0, anchor="s", y=-44)
    c.lift()
    _toast_holder["w"] = c
    try:
        root.after(ms, lambda: c.destroy() if c.winfo_exists() else None)
    except Exception:
        pass
    return c


# --------------------------------------------------------------- Sheet 对话框
class _Sheet:
    """Sheet 式模态层：白底圆角卡片，标题 15pt，按钮右对齐。"""

    def __init__(self, root, title, width=430):
        self.root = root
        self.overlay = tk.Frame(root, bg=T.BG)
        self.overlay.place(x=0, y=0, relwidth=1, relheight=1)
        self.overlay.lift()
        self.w = width
        self.frame = tk.Frame(self.overlay, bg=T.BORDER)
        self.body = tk.Frame(self.frame, bg=T.SURFACE)
        self.body.pack(fill="both", expand=True, padx=1, pady=1)
        self.title = tk.Label(self.body, text=title, font=T.F(T.S_SECTION, "bold"),
                              fg=T.LABEL, bg=T.SURFACE, anchor="w")
        self.title.pack(fill="x", padx=T.S5, pady=(T.S5, 0))

    def place(self, h):
        pw, ph = self.overlay.winfo_width(), self.overlay.winfo_height()
        x, y = (pw - self.w) // 2, (ph - h) // 2
        shadow = tk.Frame(self.overlay, bg="#dcdfe4")
        shadow.place(x=x + 3, y=y + 4, width=self.w, height=h)
        self.frame.place(x=x, y=y, width=self.w, height=h)

    def buttons(self, items):
        """items: [(文字, kind, 回调)]，从右向左排列。"""
        bar = tk.Frame(self.body, bg=T.SURFACE)
        bar.pack(fill="x", padx=T.S5, pady=(T.S3, T.S5))
        for text, kind, cb in reversed(items):
            b = ActionButton(bar, text, cb, kind)
            b.pack(side="right", padx=(T.S2, 0))
        return bar

    def close(self):
        try:
            self.root.grab_release()
        except Exception:
            pass
        self.overlay.destroy()


def message(root, text, title="提示", kind="info", buttons=("确定",)):
    """
    模态消息框：仅用于错误提示与需要确认的信息。
    主按钮样式随语义变化（错误为红色），避免用颜色装饰。
    返回被点击的按钮文本。
    """
    sh = _Sheet(root, title, width=min(460, max(360, len(text) + 200)))
    tk.Label(sh.body, text=text, font=T.F(T.S_BODY), fg=T.LABEL_2,
             bg=T.SURFACE, justify="left", anchor="w", wraplength=sh.w - 48
             ).pack(fill="x", padx=T.S5, pady=(T.S2, 0))
    result = {"value": buttons[-1]}
    bar = tk.Frame(sh.body, bg=T.SURFACE)
    bar.pack(fill="x", padx=T.S5, pady=(T.S4, T.S5))

    def choose(v):
        result["value"] = v
        sh.close()

    for i, b in enumerate(reversed(buttons)):
        is_last = i == 0
        k = "destructive" if (is_last and kind == "error") else (
            "primary" if is_last else "secondary")
        ActionButton(bar, b, lambda v=b: choose(v), k).pack(
            side="right", padx=(T.S2, 0))
    lines = max(2, len(text) // 26 + 1)
    sh.place(120 + lines * 20)
    root.grab_set()
    try:
        root.wait_variable(tk.StringVar(master=root))
    except tk.TclError:
        pass
    return result["value"]


def confirm(root, text, title="确认操作"):
    return message(root, text, title=title, kind="question",
                   buttons=("取消", "确定")) == "确定"


# --------------------------------------------------------------- 表单对话框
def form_dialog(root, title, fields, values=None, note="", ok_text="确定",
                intro=""):
    """Sheet 式表单：按 fields 生成输入行，返回 {key: 文本} 或 None。"""
    values = values or {}
    sh = _Sheet(root, title, width=470)
    if intro:
        tk.Label(sh.body, text=intro, font=T.F(T.S_BODY), fg=T.LABEL_2,
                 bg=T.SURFACE, anchor="w", justify="left",
                 wraplength=sh.w - 48).pack(fill="x", padx=T.S5,
                                            pady=(T.S1, 0))
    form = tk.Frame(sh.body, bg=T.SURFACE)
    form.pack(fill="x", padx=T.S5, pady=(T.S3, 0))
    form.columnconfigure(1, weight=1)
    entries = {}
    for i, (key, label_text, kind) in enumerate(fields):
        tk.Label(form, text=label_text, font=T.F(T.S_BODY), fg=T.LABEL_2,
                 bg=T.SURFACE, anchor="e", width=9).grid(
            row=i, column=0, sticky="e", padx=(0, T.S3), pady=T.S1 + 2)
        ent = ttk.Entry(form, font=T.F(T.S_BODY),
                        show="●" if kind == "password" else "")
        ent.insert(0, str(values.get(key, "")))
        ent.grid(row=i, column=1, sticky="we", pady=T.S1 + 2)
        entries[key] = ent

    result = {"value": None}

    def close(ok):
        if ok:
            result["value"] = {k: e.get().strip() for k, e in entries.items()}
        sh.close()

    bar = tk.Frame(sh.body, bg=T.SURFACE)
    bar.pack(fill="x", padx=T.S5, pady=(T.S4, T.S5))
    ActionButton(bar, ok_text, lambda: close(True), "primary").pack(side="right")
    ActionButton(bar, "取消", lambda: close(False)).pack(side="right",
                                                        padx=(0, T.S2))
    if note:
        tk.Label(bar, text=note, font=T.F(T.S_CAPTION), fg=T.LABEL_3,
                 bg=T.SURFACE, anchor="w").pack(side="left")
    for e in entries.values():
        e.bind("<Return>", lambda ev: close(True))
    overlay = sh.overlay
    h = 150 + len(fields) * 40 + (30 if intro else 0)
    sh.place(h)
    root.grab_set()
    if entries:
        list(entries.values())[0].focus_set()
    try:
        root.wait_variable(tk.StringVar(master=root))
    except tk.TclError:
        pass
    return result["value"]


# --------------------------------------------------------------- 表单字段
class Field:
    """一行「标签 + 输入控件」。"""

    def __init__(self, parent, row, col, label_text, widget, required=False,
                 width=None):
        self.widget = widget
        bg = _bg(parent)
        tk.Label(parent, text=label_text, font=T.F(T.S_BODY), fg=T.LABEL_2,
                 bg=bg, anchor="e", width=8).grid(row=row, column=col,
                                                  sticky="e", padx=(0, T.S3),
                                                  pady=T.S1 + 2)
        widget.grid(row=row, column=col + 1, sticky="we", padx=(0, 0),
                    pady=T.S1 + 2)
        if width:
            widget.configure(width=width)

    def get(self):
        try:
            return self.widget.get().strip()
        except tk.TclError:
            return ""

    def set(self, value):
        text = "" if value is None else str(value)
        try:
            # 只读（disabled）输入框需要临时解锁才能写入
            state = str(self.widget.cget("state"))
        except Exception:
            state = "normal"
        try:
            if state == "disabled":
                self.widget.configure(state="normal")
            self.widget.delete(0, "end")
            self.widget.insert(0, text)
        except Exception:
            try:
                self.widget.set(text)
            except Exception:
                pass
        finally:
            if state == "disabled":
                try:
                    self.widget.configure(state="disabled")
                except Exception:
                    pass

    def enable(self, on=True):
        try:
            self.widget.configure(state="normal" if on else "disabled")
        except tk.TclError:
            self.widget.configure(state="readonly" if on else "disabled")


def section_title(parent, text, bg=None):
    return tk.Label(parent, text=text, font=T.F(T.S_SECTION, "bold"),
                    fg=T.LABEL, bg=bg or _bg(parent), anchor="w")


def badge(parent, text, status="正常"):
    bg, fg = T.badge_colors(status)
    lbl = tk.Label(parent, text=text, font=T.F(T.S_CAPTION, "bold"), fg=fg,
                   bg=bg, padx=8, pady=1)
    return lbl
