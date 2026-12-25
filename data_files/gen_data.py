# -*- coding: utf-8 -*-
"""Создаёт схему, тестовые данные и готовую базу expenses.db для сервиса учёта расходов."""
import os, csv, random, sqlite3, datetime as dt
rng = random.Random(24)
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
D = dt.date

SCHEMA = """
CREATE TABLE [Категория] (
  [КодКатегории] INTEGER PRIMARY KEY AUTOINCREMENT,
  [Название] TEXT NOT NULL UNIQUE
);
CREATE TABLE [Счёт] (
  [КодСчёта] INTEGER PRIMARY KEY AUTOINCREMENT,
  [Название] TEXT NOT NULL,
  [Тип] TEXT NOT NULL,
  [НачальныйОстаток] REAL NOT NULL DEFAULT 0
);
CREATE TABLE [Расход] (
  [КодРасхода] INTEGER PRIMARY KEY AUTOINCREMENT,
  [Дата] TEXT NOT NULL,
  [Сумма] REAL NOT NULL CHECK ([Сумма] > 0),
  [Описание] TEXT,
  [КодКатегории] INTEGER NOT NULL REFERENCES [Категория]([КодКатегории]),
  [КодСчёта] INTEGER NOT NULL REFERENCES [Счёт]([КодСчёта])
);
CREATE TABLE [Доход] (
  [КодДохода] INTEGER PRIMARY KEY AUTOINCREMENT,
  [Дата] TEXT NOT NULL,
  [Сумма] REAL NOT NULL CHECK ([Сумма] > 0),
  [Источник] TEXT NOT NULL,
  [КодСчёта] INTEGER NOT NULL REFERENCES [Счёт]([КодСчёта])
);
CREATE TABLE [Бюджет] (
  [КодБюджета] INTEGER PRIMARY KEY AUTOINCREMENT,
  [Месяц] TEXT NOT NULL,
  [Лимит] REAL NOT NULL CHECK ([Лимит] > 0),
  [КодКатегории] INTEGER NOT NULL REFERENCES [Категория]([КодКатегории]),
  UNIQUE ([Месяц], [КодКатегории])
);
CREATE INDEX idx_расход_дата ON [Расход]([Дата]);
CREATE INDEX idx_доход_дата ON [Доход]([Дата]);
"""
TABLES = {  # таблица: столбцы (кроме ключа)
 "Категория": ["Название"], "Счёт": ["Название", "Тип", "НачальныйОстаток"],
 "Расход": ["Дата", "Сумма", "Описание", "КодКатегории", "КодСчёта"],
 "Доход": ["Дата", "Сумма", "Источник", "КодСчёта"], "Бюджет": ["Месяц", "Лимит", "КодКатегории"]}
KEYS = {"Категория": "КодКатегории", "Счёт": "КодСчёта", "Расход": "КодРасхода", "Доход": "КодДохода", "Бюджет": "КодБюджета"}
T = {t: [] for t in TABLES}
def add(t, *v): T[t].append(list(v)); return len(T[t])

CATS = ["Продукты", "Транспорт", "Жильё", "Коммунальные услуги", "Связь и интернет", "Здоровье", "Одежда",
        "Развлечения", "Образование", "Кафе и рестораны", "Подарки", "Прочее"]
for c in CATS: add("Категория", c)
C = {c: i + 1 for i, c in enumerate(CATS)}
add("Счёт", "Наличные", "Наличные", 5000)
add("Счёт", "Дебетовая карта", "Банковская карта", 20000)
add("Счёт", "Накопительный счёт", "Накопительный", 50000)
CASH, CARD, SAVE = 1, 2, 3

shops = ["Пятёрочка", "Магнит", "Лента", "Перекрёсток", "Рынок", "Дикси"]
cafes = ["Кофейня у дома", "Пицца с друзьями", "Обед в столовой", "Суши-бар", "Бургерная"]
fun = ["Кино", "Боулинг", "Концерт", "Подписка на музыку", "Настольные игры", "Квест"]
health = ["Аптека", "Приём врача", "Витамины", "Стоматолог"]
clothes = ["Куртка", "Кроссовки", "Футболка", "Джинсы", "Шапка"]
other = ["Ремонт телефона", "Канцтовары", "Парикмахерская", "Бытовая химия", "Почта"]
months = [(2026, m) for m in range(7, 13)]
today = D(2026, 12, 23)
for (y, m) in months:
    last = 31 if m in (7, 8, 10, 12) else 30
    def day(a, b=None):
        d = rng.randrange(a, (b or last) + 1)
        return D(y, m, min(d, last))
    def ok(d): return d <= today
    # доходы
    for d, amt, src in [(D(y, m, 5), 45000, "Зарплата (аванс)"), (D(y, m, 20), 40000, "Зарплата")]:
        if ok(d): add("Доход", d, amt, src, CARD)
    if rng.random() < 0.5 and ok(D(y, m, 15)): add("Доход", D(y, m, 15), rng.choice([5000, 8000, 12000]), "Подработка", CARD)
    if m in (9, 12): 
        if ok(D(y, m, 10)): add("Доход", D(y, m, 10), 3000, "Подарок на день рождения" if m == 12 else "Проценты по накопительному счёту", SAVE if m == 9 else CASH)
    # обязательные
    add("Расход", D(y, m, 1), 28000, "Аренда квартиры", C["Жильё"], CARD)
    if ok(D(y, m, 12)): add("Расход", D(y, m, 12), round(rng.uniform(4200, 5600), 2), "Коммунальные платежи", C["Коммунальные услуги"], CARD)
    if ok(D(y, m, 7)): add("Расход", D(y, m, 7), 650, "Мобильная связь", C["Связь и интернет"], CARD)
    if ok(D(y, m, 8)): add("Расход", D(y, m, 8), 600, "Домашний интернет", C["Связь и интернет"], CARD)
    if ok(D(y, m, 3)): add("Расход", D(y, m, 3), 2200, "Проездной на месяц", C["Транспорт"], CARD)
    # продукты
    for _ in range(rng.randrange(9, 14)):
        d = day(1)
        if ok(d): add("Расход", d, round(rng.uniform(300, 2600), 2), rng.choice(shops), C["Продукты"], rng.choice([CARD, CARD, CASH]))
    for _ in range(rng.randrange(3, 7)):
        d = day(1)
        if ok(d): add("Расход", d, rng.choice([250, 320, 450, 600, 780, 1200, 1800]), rng.choice(cafes), C["Кафе и рестораны"], rng.choice([CARD, CASH]))
    for _ in range(rng.randrange(1, 4)):
        d = day(1)
        if ok(d): add("Расход", d, rng.choice([300, 450, 600, 900, 1500, 2200]), rng.choice(fun), C["Развлечения"], CARD)
    for _ in range(rng.randrange(0, 3)):
        d = day(1)
        if ok(d): add("Расход", d, rng.choice([120, 200, 260, 380]), "Такси", C["Транспорт"], CARD)
    if rng.random() < 0.6:
        d = day(1)
        if ok(d): add("Расход", d, round(rng.uniform(350, 3500), 2), rng.choice(health), C["Здоровье"], CARD)
    if rng.random() < 0.4:
        d = day(1)
        if ok(d): add("Расход", d, round(rng.uniform(1500, 7500), 2), rng.choice(clothes), C["Одежда"], CARD)
    if m in (7, 9, 10):
        d = D(y, m, 14)
        if ok(d): add("Расход", d, 3000, "Онлайн-курс английского", C["Образование"], CARD)
    if rng.random() < 0.7:
        d = day(1)
        if ok(d): add("Расход", d, rng.choice([180, 350, 540, 900, 1400]), rng.choice(other), C["Прочее"], rng.choice([CARD, CASH]))
    if m == 12:
        for d in (D(y, m, 18), D(y, m, 21)):
            if ok(d): add("Расход", d, rng.choice([1800, 2600, 3200, 4500]), "Новогодний подарок", C["Подарки"], CARD)
    if m == 8 and ok(D(y, m, 22)): add("Расход", D(y, m, 22), 2500, "Подарок на день рождения друга", C["Подарки"], CARD)
    # бюджеты на месяц
    key = "%d-%02d" % (y, m)
    for c, lim in [("Продукты", 18000), ("Кафе и рестораны", 5000), ("Развлечения", 4000), ("Транспорт", 4500),
                   ("Одежда", 6000), ("Здоровье", 4000), ("Подарки", 5000)]:
        add("Бюджет", key, lim, C[c])
# перевод в накопления: дохода «Накопления» нет, остаток на накопительном счёте стартовый
T["Расход"].sort(key=lambda r: r[0]); T["Доход"].sort(key=lambda r: r[0])

def val(v): return v.isoformat() if isinstance(v, dt.date) else v
def lit(v):
    v = val(v)
    if v is None: return "NULL"
    if isinstance(v, str): return "'" + v.replace("'", "''") + "'"
    return repr(v) if isinstance(v, float) else str(v)

with open(os.path.join(HERE, "schema.sql"), "w", encoding="utf-8") as f: f.write(SCHEMA.strip() + "\n")
with open(os.path.join(HERE, "demo_data.sql"), "w", encoding="utf-8") as f:
    for t, cols in TABLES.items():
        names = ", ".join("[%s]" % c for c in ["Код" + KEYS[t][3:]] + cols) if False else ", ".join("[%s]" % c for c in [KEYS[t]] + cols)
        for n, row in enumerate(T[t], 1):
            f.write("INSERT INTO [%s] (%s) VALUES (%s);\n" % (t, names, ", ".join(lit(v) for v in [n] + row)))
for t, cols in TABLES.items():
    with open(os.path.join(HERE, "csv", t + ".csv"), "w", encoding="utf-8-sig", newline="") as f:
        w = csv.writer(f, delimiter=";"); w.writerow([KEYS[t]] + cols)
        for n, row in enumerate(T[t], 1): w.writerow([n] + ["" if v is None else val(v) for v in row])
p = os.path.join(ROOT, "expenses.db")
if os.path.exists(p): os.remove(p)
c = sqlite3.connect(p); c.executescript(open(os.path.join(HERE, "schema.sql"), encoding="utf-8").read())
c.executescript(open(os.path.join(HERE, "demo_data.sql"), encoding="utf-8").read()); c.commit(); c.close()
print({t: len(r) for t, r in T.items()})
