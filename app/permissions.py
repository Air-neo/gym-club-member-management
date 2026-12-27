# -*- coding: utf-8 -*-
"""角色与权限定义：权限等级 3=管理员、2=操作员、1=收银员。

取值含义：2 = 读写，1 = 只读，0 = 无权限。
界面导航与各页面的按钮使能状态均以此为唯一依据。
"""

ROLE_NAMES = {3: "管理员", 2: "操作员", 1: "收银员"}

FUNC_NAMES = {
    "member": "会员管理",
    "card": "会员卡管理",
    "consume": "消费管理",
    "query": "查询统计",
    "system": "系统管理",
    "about": "版权信息",
    "home": "首页",
}

PERMISSIONS = {
    3: {"home": 2, "member": 2, "card": 2, "consume": 2, "query": 2,
        "system": 2, "about": 2},
    2: {"home": 2, "member": 2, "card": 2, "consume": 2, "query": 2,
        "system": 0, "about": 2},
    1: {"home": 2, "member": 1, "card": 1, "consume": 2, "query": 1,
        "system": 0, "about": 2},
}


def level_of(func_key, level):
    """返回某等级对某功能模块的权限值。"""
    return PERMISSIONS.get(level, {}).get(func_key, 0)


def can_open(func_key, level):
    return level_of(func_key, level) > 0


def can_write(func_key, level):
    return level_of(func_key, level) >= 2
