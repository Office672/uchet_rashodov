# -*- coding: utf-8 -*-
# Создаёт базу expenses.db (таблицы + тестовые данные), если её ещё нет или она пустая.
# Запуск:  python init_db.py            (пересоздать с нуля:  python init_db.py --force)
import os, sys, sqlite3

BASE = os.path.dirname(os.path.abspath(__file__))
DB = os.path.join(BASE, "expenses.db")
DATA = os.path.join(BASE, "data_files")

def has_data():
    if not os.path.exists(DB):
        return False
    try:
        conn = sqlite3.connect(DB)
        n = conn.execute("SELECT COUNT(*) FROM [Расход]").fetchone()[0]
        conn.close()
        return n > 0
    except sqlite3.Error:
        return False

if has_data() and "--force" not in sys.argv:
    print("База expenses.db уже готова.")
    sys.exit(0)

if os.path.exists(DB):
    os.remove(DB)
conn = sqlite3.connect(DB)
for name in ("schema.sql", "demo_data.sql"):
    with open(os.path.join(DATA, name), encoding="utf-8") as f:
        conn.executescript(f.read())
conn.commit()
conn.close()
print("Готово: создана база expenses.db")
