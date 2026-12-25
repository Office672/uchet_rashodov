# -*- coding: utf-8 -*-
"""Работа с базой данных SQLite (файл expenses.db)."""
import os, re, sqlite3

BASE = os.path.dirname(os.path.abspath(__file__))
DB_PATH = os.path.join(BASE, "expenses.db")

def _like(pattern, text):
    """LIKE без учёта регистра для русских букв."""
    if pattern is None or text is None: return None
    rx = "^" + re.escape(pattern).replace("%", ".*").replace("_", ".") + "$"
    return 1 if re.match(rx, str(text), re.I | re.S) else 0

def connect():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    conn.create_function("LIKE", 2, _like)
    return conn

def query(sql, params=()):
    """Вернуть список строк (каждая строка - словарь)."""
    conn = connect()
    try:
        return [dict(r) for r in conn.execute(sql, params).fetchall()]
    finally:
        conn.close()

def query_one(sql, params=()):
    rows = query(sql, params)
    return rows[0] if rows else None

def scalar(sql, params=()):
    conn = connect()
    try:
        row = conn.execute(sql, params).fetchone()
        return row[0] if row else None
    finally:
        conn.close()

def execute(sql, params=()):
    """Выполнить INSERT / UPDATE / DELETE. Возвращает id добавленной записи."""
    conn = connect()
    try:
        cur = conn.execute(sql, params)
        conn.commit()
        return cur.lastrowid
    finally:
        conn.close()
