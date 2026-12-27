# -*- coding: utf-8 -*-
"""健身俱乐部会员管理系统 —— 启动脚本。

用法：
    python3 run.py                       # 打开登录界面
    python3 run.py --user admin          # 直接以 admin 进入主界面
    python3 run.py --user admin --page member
"""
import os
import sys

BASE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, BASE)
sys.path.insert(0, os.path.join(BASE, "libs"))

from app.application import main  # noqa: E402

if __name__ == "__main__":
    main()
