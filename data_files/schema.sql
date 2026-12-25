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
