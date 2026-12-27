# -*- coding: utf-8 -*-
"""各功能页面集合。"""
from .about import AboutPage
from .card import CardPage
from .consume import ConsumePage
from .home import HomePage
from .member import MemberPage
from .query import QueryPage
from .sysuser import SysUserPage

# 页面键 -> (类, 左侧导航标题)
PAGES = {
    "home": HomePage,
    "member": MemberPage,
    "card": CardPage,
    "consume": ConsumePage,
    "query": QueryPage,
    "system": SysUserPage,
    "about": AboutPage,
}

__all__ = ["PAGES", "HomePage", "MemberPage", "CardPage", "ConsumePage",
           "QueryPage", "SysUserPage", "AboutPage"]
