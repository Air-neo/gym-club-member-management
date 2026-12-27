# -*- coding: utf-8 -*-
"""
设计令牌与 ttk 样式
--------------------------------------------------------------------------
按 Apple Human Interface Guidelines 组织：

* 字体（typography.md › Ensuring legibility）：使用系统字体，macOS 正文 13pt，
  最小 11pt；层级靠字重与字号表达，全系统只用一套字族。
* 颜色（color.md › Specifications）：使用语义色角色（label / secondaryLabel /
  separator / systemBlue），一个颜色只表达一种含义；正文对比度 ≥ 4.5:1。
* 间距（layout.md）：4/8/12/16/20/24 的 8 点栅格，外边距 20。
* 控件尺寸（accessibility.md › Mobility）：macOS 控件默认高度 28，最小 20；
  本系统统一 30。
"""
import tkinter.font as tkfont
from tkinter import ttk

# ------------------------------------------------------------------ 语义色
BG = "#f5f5f7"            # windowBackground
SURFACE = "#ffffff"        # 卡片 / 表格底色
SURFACE_2 = "#fbfbfd"      # 工具栏、表头
SURFACE_3 = "#f0f0f3"      # 分组内的次级填充

LABEL = "#1d1d1f"          # label
LABEL_2 = "#5c5c63"        # secondaryLabel（白底 6.6:1）
LABEL_3 = "#6e6e73"        # tertiaryLabel（白底 4.9:1）

HAIRLINE = "#e3e3e6"       # separator（内容层）
BORDER = "#d2d2d7"         # separator（控件描边）

ACCENT = "#007aff"         # systemBlue：焦点环、选中
ACCENT_FILL = "#0071ec"    # 主按钮底色（配白字达 4.5:1）
ACCENT_TEXT = "#0062ce"    # 浅底上的蓝色文字
ACCENT_DARK = "#0058b0"    # 小字强调（对比度 ≥ 6:1）
ACCENT_TINT = "#e9f2ff"    # 选中行底色

GREEN = "#1e7b34"
GREEN_TINT = "#e9f5ec"
RED = "#d70015"
RED_TINT = "#fdecef"
ORANGE = "#a35a00"
ORANGE_TINT = "#fff3e2"
GRAY_TINT = "#f0f0f3"

# ------------------------------------------------------------- 字号（pt）
S_TITLE = 22       # 页面大标题
S_SECTION = 15     # 区块标题
S_BODY = 13        # 正文 / 控件
S_LABEL = 12       # 次级标签
S_CAPTION = 11     # 注释、表头、状态栏

# ------------------------------------------------------------- 间距 / 圆角
S1, S2, S3, S4, S5, S6 = 4, 8, 12, 16, 20, 24
MARGIN = 20
RADIUS = 10
RADIUS_S = 7       # 按钮、输入框
CONTROL_H = 30

FAMILY = ".AppleSystemUIFont"
MONO = "SF Mono"

_styles_ready = False


def _pick_family(root):
    """优先使用系统字体（SF），其 CJK 由系统自动回退到苹方。"""
    try:
        installed = set(tkfont.families(root))
    except Exception:
        return FAMILY
    if FAMILY in tkfont.nametofont("TkDefaultFont").actual().get("family", ""):
        return FAMILY
    for name in (".AppleSystemUIFont", "SF Pro Text", "Helvetica Neue",
                 "PingFang SC"):
        if name in installed:
            return name
    return "Helvetica Neue"


def init(root):
    """初始化字体与全部 ttk 样式，程序启动时调用一次。"""
    global FAMILY, MONO, _styles_ready
    FAMILY = _pick_family(root)
    fams = set(tkfont.families(root))
    MONO = "SF Mono" if "SF Mono" in fams else ("Menlo" if "Menlo" in fams
                                                else FAMILY)
    if _styles_ready:
        return ttk.Style(root)
    style = ttk.Style(root)
    try:
        style.theme_use("clam")   # 脱离原生外观，全部由令牌控制
    except Exception:
        pass

    root.option_add("*Font", F(S_BODY))
    style.configure(".", background=BG, foreground=LABEL, font=F(S_BODY),
                    borderwidth=0, focuscolor=ACCENT)
    style.configure("TFrame", background=BG)
    style.configure("TLabel", background=BG, foreground=LABEL)
    style.configure("Card.TFrame", background=SURFACE)
    style.configure("Muted.TLabel", background=BG, foreground=LABEL_2)

    # 输入框：30pt 高，1px 描边，聚焦时显示强调色描边
    style.configure("TEntry", fieldbackground=SURFACE, foreground=LABEL,
                    bordercolor=BORDER, lightcolor=BORDER, darkcolor=BORDER,
                    padding=(8, 6), insertcolor=LABEL, insertwidth=1)
    style.map("TEntry",
              bordercolor=[("focus", ACCENT)],
              lightcolor=[("focus", ACCENT)],
              darkcolor=[("focus", ACCENT)],
              fieldbackground=[("disabled", SURFACE_3)],
              foreground=[("disabled", LABEL_3)])
    style.configure("TCombobox", fieldbackground=SURFACE, background=SURFACE,
                    foreground=LABEL, bordercolor=BORDER,
                    lightcolor=BORDER, darkcolor=BORDER, arrowcolor=LABEL_2,
                    arrowsize=13, padding=(7, 5))
    style.map("TCombobox",
              fieldbackground=[("readonly", SURFACE), ("disabled", SURFACE_3)],
              foreground=[("disabled", LABEL_3)],
              bordercolor=[("focus", ACCENT), ("readonly", BORDER)],
              lightcolor=[("focus", ACCENT)],
              darkcolor=[("focus", ACCENT)])
    root.option_add("*TCombobox*Listbox.font", F(S_BODY))
    root.option_add("*TCombobox*Listbox.background", SURFACE)
    root.option_add("*TCombobox*Listbox.foreground", LABEL)
    root.option_add("*TCombobox*Listbox.selectBackground", ACCENT_TINT)
    root.option_add("*TCombobox*Listbox.selectForeground", LABEL)
    root.option_add("*TCombobox*Listbox.borderWidth", 0)

    # 表格：34pt 行高，表头 11pt semibold，无斑马纹（用留白与悬停区分行）
    style.configure("Treeview", background=SURFACE, fieldbackground=SURFACE,
                    foreground=LABEL, rowheight=34, borderwidth=0,
                    relief="flat", font=F(S_BODY))
    style.map("Treeview",
              background=[("selected", ACCENT_TINT)],
              foreground=[("selected", LABEL)])
    style.configure("Treeview.Heading", background=SURFACE_2,
                    foreground=LABEL_2, font=F(S_CAPTION, "bold"),
                    relief="flat", padding=(10, 9), borderwidth=0)
    style.map("Treeview.Heading",
              background=[("active", SURFACE_3)],
              foreground=[("active", LABEL)])
    style.configure("Treeview.Side", background=BG, fieldbackground=BG,
                    rowheight=30, font=F(S_BODY), borderwidth=0, relief="flat")
    style.map("Treeview.Side",
              background=[("selected", ACCENT_TINT)],
              foreground=[("selected", LABEL)])
    style.layout("Treeview.Side", style.layout("Treeview"))

    # 滚动条：系统风格的窄条
    for orient in ("Vertical", "Horizontal"):
        style.configure("%s.TScrollbar" % orient, background="#c7c7cc",
                        troughcolor=SURFACE, bordercolor=SURFACE,
                        arrowcolor=LABEL_2, borderwidth=0, width=10)
        style.map("%s.TScrollbar" % orient,
                  background=[("active", "#a8a8ad")])

    style.configure("TSeparator", background=HAIRLINE)
    style.configure("TNotebook", background=BG, borderwidth=0)
    style.configure("TNotebook.Tab", background=SURFACE_3, foreground=LABEL_2,
                    padding=(16, 7), borderwidth=0, font=F(S_BODY))
    style.map("TNotebook.Tab",
              background=[("selected", SURFACE)],
              foreground=[("selected", LABEL)])
    _styles_ready = True
    return style


# --------------------------------------------------------------------- 字体
def F(size=S_BODY, weight="normal"):
    """系统字体。weight: normal / bold。"""
    return (FAMILY, size, weight)


def M(size=S_BODY, weight="normal"):
    """等宽字体，用于编号、金额等需要对齐的数据。"""
    return (MONO, size, weight)


def title():    return F(S_TITLE, "bold")
def section():  return F(S_SECTION, "bold")
def body():     return F(S_BODY)
def body_bold(): return F(S_BODY, "bold")
def caption():  return F(S_CAPTION)


# ------------------------------------------------------------------ 工具函数
def mix(color_a, color_b, ratio):
    """按比例混合两种颜色。"""
    def rgb(c):
        c = c.lstrip("#")
        return tuple(int(c[i:i + 2], 16) for i in (0, 2, 4))
    a, b = rgb(color_a), rgb(color_b)
    return "#%02x%02x%02x" % tuple(
        int(a[i] + (b[i] - a[i]) * ratio) for i in range(3))


def luminance(hex_color):
    def ch(c):
        c = c.lstrip("#")
        v = [int(c[i:i + 2], 16) / 255 for i in (0, 2, 4)]
        v = [x / 12.92 if x <= 0.03928 else ((x + 0.055) / 1.055) ** 2.4
             for x in v]
        return 0.2126 * v[0] + 0.7152 * v[1] + 0.0722 * v[2]
    return ch(hex_color)


def contrast(fg, bg):
    """两色对比度，用于自检是否符合 4.5:1。"""
    l1, l2 = luminance(fg), luminance(bg)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def badge_colors(status):
    """卡状态 -> (底色, 文字色)，颜色含义全系统唯一。"""
    if status == "正常":
        return GREEN_TINT, GREEN
    if status == "禁用":
        return RED_TINT, RED
    return GRAY_TINT, LABEL_2


PALETTE = {
    "bg": BG, "surface": SURFACE, "surface2": SURFACE_2, "label": LABEL,
    "label2": LABEL_2, "hairline": HAIRLINE, "border": BORDER,
    "accent": ACCENT, "accent_fill": ACCENT_FILL, "accent_text": ACCENT_TEXT,
    "accent_tint": ACCENT_TINT, "green": GREEN, "red": RED, "orange": ORANGE,
}
