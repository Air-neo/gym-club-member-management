# -*- coding: utf-8 -*-
"""
数据访问层
--------------------------------------------------------------------------
本模块封装了数据库连接、查询、更新与事务处理，是"控件数据源"的底层实现。
界面层（各页面、表格控件）不直接书写连接代码，统一调用本模块的 Database 对象，
与 Visual Studio 中"数据源配置向导 + 数据集(DataSet)"的作用相对应。
"""
import json
import os
from contextlib import contextmanager

import pymysql

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CONFIG_PATH = os.path.join(BASE_DIR, "config.json")

# 数据库连接默认参数（与实验14中建立的 fitness_club 库一致）
DEFAULT_CONFIG = {
    "host": "127.0.0.1",
    "port": 3306,
    "user": "root",
    "password": os.environ.get("FITNESS_CLUB_DB_PASSWORD", ""),  # set via env or config.json, never commit real password
    "database": "fitness_club",
    "charset": "utf8mb4",
}


class DBError(Exception):
    """数据访问异常，界面层捕获后以消息框形式提示用户。"""


def load_config():
    """读取 config.json；若不存在则返回默认配置。"""
    cfg = dict(DEFAULT_CONFIG)
    if os.path.exists(CONFIG_PATH):
        try:
            with open(CONFIG_PATH, "r", encoding="utf-8") as fp:
                cfg.update(json.load(fp))
        except Exception:
            pass
    return cfg


def save_config(cfg):
    """保存连接参数，便于在系统内切换数据库。"""
    data = {k: cfg.get(k, DEFAULT_CONFIG[k]) for k in DEFAULT_CONFIG}
    data["port"] = int(data["port"])
    with open(CONFIG_PATH, "w", encoding="utf-8") as fp:
        json.dump(data, fp, ensure_ascii=False, indent=2)
    return data


class Database:
    """数据库访问对象（单例使用），相当于 VS 中的强类型数据集。"""

    def __init__(self, config=None):
        self.config = config or load_config()
        self.conn = None
        self.server_version = ""

    # ------------------------------------------------------------------ 连接
    @property
    def connected(self):
        return self.conn is not None and bool(getattr(self.conn, "open", False))

    def connect(self):
        """建立连接，失败时抛出 DBError。"""
        try:
            self.conn = pymysql.connect(
                host=self.config["host"],
                port=int(self.config["port"]),
                user=self.config["user"],
                password=self.config["password"],
                database=self.config["database"],
                charset=self.config.get("charset", "utf8mb4"),
                autocommit=False,
                connect_timeout=6,
            )
        except pymysql.MySQLError as exc:
            self.conn = None
            raise DBError(self._friendly(exc)) from exc
        try:
            with self.conn.cursor() as cur:
                cur.execute("SELECT VERSION()")
                self.server_version = cur.fetchone()[0]
        except pymysql.MySQLError:
            self.server_version = ""
        return self

    def reconnect(self, config=None):
        if config:
            self.config = dict(config)
        self.close()
        return self.connect()

    def close(self):
        if self.conn is not None:
            try:
                self.conn.close()
            except Exception:
                pass
            self.conn = None

    def ping(self):
        """检测连接是否可用。"""
        if not self.connected:
            return False
        try:
            self.conn.ping(reconnect=True)
            return True
        except pymysql.MySQLError:
            return False

    def _ensure(self):
        if not self.ping():
            try:
                self.connect()
            except DBError:
                raise
        return self.conn

    @staticmethod
    def _friendly(exc):
        code = exc.args[0] if exc.args else 0
        msg = exc.args[1] if len(exc.args) > 1 else str(exc)
        mapping = {
            1045: "用户名或密码错误，无法连接数据库服务器。",
            1049: "数据库不存在，请确认 fitness_club 已创建。",
            2003: "无法连接数据库服务器，请确认 MySQL 服务已启动。",
            1451: "该记录已被其他表引用，不能直接删除。",
            1452: "外键约束失败：关联的主记录不存在。",
            1062: "主键或唯一约束冲突：编号已存在。",
            3819: "字段取值不满足约束条件。",
        }
        return mapping.get(code, "数据库操作失败：%s" % msg)

    # ------------------------------------------------------------------ 查询
    def query(self, sql, args=None):
        """执行查询，返回 (列名列表, 数据行列表)。"""
        conn = self._ensure()
        try:
            with conn.cursor() as cur:
                if args:
                    cur.execute(sql, args)
                else:
                    cur.execute(sql)
                columns = [d[0] for d in cur.description] if cur.description else []
                rows = cur.fetchall()
            conn.commit()  # 结束只读事务，避免长事务占用
            return columns, rows
        except pymysql.MySQLError as exc:
            conn.rollback()
            raise DBError(self._friendly(exc)) from exc

    def query_dicts(self, sql, args=None):
        """执行查询，返回字典列表，便于按字段名取值。"""
        columns, rows = self.query(sql, args)
        return [dict(zip(columns, row)) for row in rows]

    def scalar(self, sql, args=None, default=None):
        """返回单值（首行首列）。"""
        columns, rows = self.query(sql, args)
        if rows and rows[0] and rows[0][0] is not None:
            return rows[0][0]
        return default

    # ------------------------------------------------------------------ 更新
    def execute(self, sql, args=None):
        """执行 INSERT/UPDATE/DELETE，返回受影响行数。"""
        conn = self._ensure()
        try:
            with conn.cursor() as cur:
                affected = cur.execute(sql, args) if args else cur.execute(sql)
            conn.commit()
            return affected
        except pymysql.MySQLError as exc:
            conn.rollback()
            raise DBError(self._friendly(exc)) from exc

    def insert(self, sql, args=None):
        """执行插入并返回自增主键。"""
        conn = self._ensure()
        try:
            with conn.cursor() as cur:
                if args:
                    cur.execute(sql, args)
                else:
                    cur.execute(sql)
                new_id = cur.lastrowid
            conn.commit()
            return new_id
        except pymysql.MySQLError as exc:
            conn.rollback()
            raise DBError(self._friendly(exc)) from exc

    @contextmanager
    def transaction(self):
        """
        事务上下文：用于"消费登记 = 扣款 + 写消费记录"这类必须成组的操作。
        任何一步失败则整体回滚，保证卡内余额与流水一致。
        """
        conn = self._ensure()
        cursor = conn.cursor()
        try:
            conn.begin()
            yield cursor
            conn.commit()
        except pymysql.MySQLError as exc:
            conn.rollback()
            raise DBError(self._friendly(exc)) from exc
        except Exception:
            conn.rollback()
            raise
        finally:
            cursor.close()

    # ------------------------------------------------------------ 连接信息
    def info(self):
        return {
            "host": self.config["host"],
            "port": self.config["port"],
            "user": self.config["user"],
            "database": self.config["database"],
            "version": self.server_version or "未知",
        }

    def table_counts(self):
        """各表记录数，供首页与状态栏显示。"""
        names = ["MEMBER", "CARD", "DEPOSIT", "CONSUME", "BAN_LOG", "SYS_USER"]
        counts = {}
        for name in names:
            try:
                counts[name] = self.scalar("SELECT COUNT(*) FROM %s" % name, default=0)
            except DBError:
                counts[name] = 0
        return counts


# 全局数据库对象，界面层通过 db 模块直接引用
_database = Database()


def get_db():
    return _database


def set_config(cfg):
    """更新连接参数并重新连接。"""
    cfg = save_config(cfg)
    _database.reconnect(cfg)
    return _database
