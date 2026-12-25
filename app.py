# -*- coding: utf-8 -*-
"""Веб-сервис учёта расходов (Flask + SQLite)."""
import csv, io, datetime as dt
from flask import Flask, render_template, request, redirect, url_for, flash, abort, Response
from db import query, query_one, scalar, execute

app = Flask(__name__)
app.secret_key = "expenses-demo"
ACCOUNT_TYPES = ["Наличные", "Банковская карта", "Накопительный"]
MONTH_NAMES = ["январь", "февраль", "март", "апрель", "май", "июнь", "июль", "август", "сентябрь", "октябрь", "ноябрь", "декабрь"]

# ---------- фильтры для шаблонов ----------
@app.template_filter("money")
def money(v):
    v = float(v or 0)
    s = ("{:,.0f}" if abs(v - round(v)) < 0.005 else "{:,.2f}").format(v)
    return s.replace(",", "\u00a0") + "\u00a0₽"

@app.template_filter("date")
def fdate(v):
    return dt.date.fromisoformat(v[:10]).strftime("%d.%m.%Y") if v else "—"

@app.template_filter("month")
def fmonth(v):
    y, m = v.split("-")
    return "%s %s" % (MONTH_NAMES[int(m) - 1], y)

# ---------- вспомогательные функции ----------
def all_months():
    """Месяцы, в которых есть записи (новые сверху)."""
    rows = query("""SELECT substr([Дата], 1, 7) AS m FROM [Расход] UNION SELECT substr([Дата], 1, 7) FROM [Доход]
                    UNION SELECT [Месяц] FROM [Бюджет] ORDER BY m DESC""")
    return [r["m"] for r in rows]

def pick_month(param):
    months = all_months()
    if param and len(param) == 7: return param, months
    today = dt.date.today().strftime("%Y-%m")
    return (today if today in months or not months else months[0]), months

def parse_amount(text):
    value = float((text or "").strip().replace(",", ".").replace(" ", "").replace("\u00a0", ""))
    if value <= 0: raise ValueError
    return round(value, 2)

def parse_date(text):
    return dt.date.fromisoformat(text).isoformat()

# ---------- главная ----------
@app.route("/")
def index():
    m, months = pick_month(request.args.get("m"))
    income = scalar("SELECT SUM([Сумма]) FROM [Доход] WHERE substr([Дата], 1, 7) = ?", (m,)) or 0
    spent = scalar("SELECT SUM([Сумма]) FROM [Расход] WHERE substr([Дата], 1, 7) = ?", (m,)) or 0
    by_cat = query("""SELECT k.[Название], SUM(r.[Сумма]) AS s FROM [Расход] AS r JOIN [Категория] AS k ON r.[КодКатегории] = k.[КодКатегории]
                      WHERE substr(r.[Дата], 1, 7) = ? GROUP BY k.[Название] ORDER BY s DESC""", (m,))
    biggest = by_cat[0]["s"] if by_cat else 1
    last = query("""SELECT r.[КодРасхода], r.[Дата], r.[Сумма], r.[Описание], k.[Название] AS [Категория]
                    FROM [Расход] AS r JOIN [Категория] AS k ON r.[КодКатегории] = k.[КодКатегории]
                    ORDER BY r.[Дата] DESC, r.[КодРасхода] DESC LIMIT 8""")
    over = query("""SELECT k.[Название], b.[Лимит], (SELECT SUM(r.[Сумма]) FROM [Расход] AS r WHERE r.[КодКатегории] = b.[КодКатегории]
                    AND substr(r.[Дата], 1, 7) = b.[Месяц]) AS [Потрачено]
                    FROM [Бюджет] AS b JOIN [Категория] AS k ON b.[КодКатегории] = k.[КодКатегории] WHERE b.[Месяц] = ?""", (m,))
    over = [o for o in over if (o["Потрачено"] or 0) > o["Лимит"]]
    return render_template("index.html", m=m, months=months, income=income, spent=spent, by_cat=by_cat, biggest=biggest, last=last, over=over)

# ---------- расходы ----------
def expense_rows():
    m = request.args.get("m", ""); cat = request.args.get("cat", ""); acc = request.args.get("acc", ""); qs = (request.args.get("q") or "").strip()
    where, par = [], []
    if m: where.append("substr(r.[Дата], 1, 7) = ?"); par.append(m)
    if cat.isdigit(): where.append("r.[КодКатегории] = ?"); par.append(int(cat))
    if acc.isdigit(): where.append("r.[КодСчёта] = ?"); par.append(int(acc))
    if qs: where.append("r.[Описание] LIKE ?"); par.append("%" + qs + "%")
    rows = query("""SELECT r.[КодРасхода], r.[Дата], r.[Сумма], r.[Описание], k.[Название] AS [Категория], s.[Название] AS [Счёт]
        FROM ([Расход] AS r JOIN [Категория] AS k ON r.[КодКатегории] = k.[КодКатегории]) JOIN [Счёт] AS s ON r.[КодСчёта] = s.[КодСчёта]
        """ + ("WHERE " + " AND ".join(where) if where else "") + " ORDER BY r.[Дата] DESC, r.[КодРасхода] DESC", par)
    return rows, dict(m=m, cat=cat, acc=acc, q=qs)

@app.route("/expenses")
def expenses():
    rows, f = expense_rows()
    return render_template("expenses.html", rows=rows, f=f, total=sum(r["Сумма"] for r in rows), months=all_months(),
                           cats=query("SELECT * FROM [Категория] ORDER BY [Название]"), accs=query("SELECT * FROM [Счёт] ORDER BY [КодСчёта]"))

@app.route("/expenses.csv")
def expenses_csv():
    rows, _ = expense_rows()
    out = io.StringIO(); w = csv.writer(out, delimiter=";")
    w.writerow(["Дата", "Сумма", "Категория", "Счёт", "Описание"])
    for r in rows: w.writerow([r["Дата"], str(r["Сумма"]).replace(".", ","), r["Категория"], r["Счёт"], r["Описание"] or ""])
    return Response("\ufeff" + out.getvalue(), mimetype="text/csv", headers={"Content-Disposition": "attachment; filename=expenses.csv"})

@app.route("/expenses/new", methods=["GET", "POST"])
@app.route("/expenses/<int:eid>/edit", methods=["GET", "POST"])
def expense_form(eid=None):
    e = query_one("SELECT * FROM [Расход] WHERE [КодРасхода] = ?", (eid,)) if eid else {"Дата": dt.date.today().isoformat()}
    if eid and not e: abort(404)
    if request.method == "POST":
        f = request.form
        try:
            vals = (parse_date(f["date"]), parse_amount(f["amount"]), (f.get("descr") or "").strip() or None, int(f["cat"]), int(f["acc"]))
        except (ValueError, KeyError):
            flash("Проверьте дату и сумму (сумма должна быть больше нуля).", "err")
            e = {"Дата": f.get("date"), "Сумма": f.get("amount"), "Описание": f.get("descr"), "КодКатегории": f.get("cat"), "КодСчёта": f.get("acc")}
        else:
            if eid: execute("UPDATE [Расход] SET [Дата]=?, [Сумма]=?, [Описание]=?, [КодКатегории]=?, [КодСчёта]=? WHERE [КодРасхода]=?", vals + (eid,))
            else: execute("INSERT INTO [Расход] ([Дата],[Сумма],[Описание],[КодКатегории],[КодСчёта]) VALUES (?,?,?,?,?)", vals)
            flash("Расход сохранён.", "ok"); return redirect(url_for("expenses"))
    return render_template("expense_form.html", e=e, eid=eid, cats=query("SELECT * FROM [Категория] ORDER BY [Название]"), accs=query("SELECT * FROM [Счёт] ORDER BY [КодСчёта]"))

@app.post("/expenses/<int:eid>/delete")
def expense_delete(eid):
    execute("DELETE FROM [Расход] WHERE [КодРасхода] = ?", (eid,))
    flash("Расход удалён.", "ok"); return redirect(url_for("expenses"))

# ---------- доходы ----------
@app.route("/incomes")
def incomes():
    m = request.args.get("m", "")
    rows = query("""SELECT i.[КодДохода], i.[Дата], i.[Сумма], i.[Источник], s.[Название] AS [Счёт] FROM [Доход] AS i JOIN [Счёт] AS s ON i.[КодСчёта] = s.[КодСчёта]
                    """ + ("WHERE substr(i.[Дата], 1, 7) = ? " if m else "") + "ORDER BY i.[Дата] DESC, i.[КодДохода] DESC", (m,) if m else ())
    return render_template("incomes.html", rows=rows, m=m, months=all_months(), total=sum(r["Сумма"] for r in rows))

@app.route("/incomes/new", methods=["GET", "POST"])
@app.route("/incomes/<int:iid>/edit", methods=["GET", "POST"])
def income_form(iid=None):
    e = query_one("SELECT * FROM [Доход] WHERE [КодДохода] = ?", (iid,)) if iid else {"Дата": dt.date.today().isoformat()}
    if iid and not e: abort(404)
    if request.method == "POST":
        f = request.form
        try:
            src = (f.get("src") or "").strip()
            if not src: raise ValueError
            vals = (parse_date(f["date"]), parse_amount(f["amount"]), src, int(f["acc"]))
        except (ValueError, KeyError):
            flash("Заполните дату, сумму (больше нуля) и источник.", "err")
            e = {"Дата": f.get("date"), "Сумма": f.get("amount"), "Источник": f.get("src"), "КодСчёта": f.get("acc")}
        else:
            if iid: execute("UPDATE [Доход] SET [Дата]=?, [Сумма]=?, [Источник]=?, [КодСчёта]=? WHERE [КодДохода]=?", vals + (iid,))
            else: execute("INSERT INTO [Доход] ([Дата],[Сумма],[Источник],[КодСчёта]) VALUES (?,?,?,?)", vals)
            flash("Доход сохранён.", "ok"); return redirect(url_for("incomes"))
    return render_template("income_form.html", e=e, iid=iid, accs=query("SELECT * FROM [Счёт] ORDER BY [КодСчёта]"))

@app.post("/incomes/<int:iid>/delete")
def income_delete(iid):
    execute("DELETE FROM [Доход] WHERE [КодДохода] = ?", (iid,))
    flash("Доход удалён.", "ok"); return redirect(url_for("incomes"))

# ---------- категории и счета ----------
@app.route("/categories", methods=["GET", "POST"])
def categories():
    if request.method == "POST":
        name = (request.form.get("name") or "").strip()
        cid = request.form.get("id")
        if not name: flash("Введите название.", "err")
        elif query_one("SELECT 1 FROM [Категория] WHERE [Название] = ? AND [КодКатегории] <> ?", (name, int(cid or 0))): flash("Такая категория уже есть.", "err")
        elif cid: execute("UPDATE [Категория] SET [Название] = ? WHERE [КодКатегории] = ?", (name, int(cid))); flash("Категория переименована.", "ok")
        else: execute("INSERT INTO [Категория] ([Название]) VALUES (?)", (name,)); flash("Категория добавлена.", "ok")
        return redirect(url_for("categories"))
    rows = query("""SELECT k.[КодКатегории], k.[Название], (SELECT COUNT(*) FROM [Расход] AS r WHERE r.[КодКатегории] = k.[КодКатегории]) AS [Записей],
                    (SELECT SUM(r.[Сумма]) FROM [Расход] AS r WHERE r.[КодКатегории] = k.[КодКатегории]) AS [Всего] FROM [Категория] AS k ORDER BY k.[Название]""")
    return render_template("categories.html", rows=rows)

@app.post("/categories/<int:cid>/delete")
def category_delete(cid):
    if scalar("SELECT COUNT(*) FROM [Расход] WHERE [КодКатегории] = ?", (cid,)): flash("Нельзя удалить: в категории есть расходы.", "err")
    else:
        execute("DELETE FROM [Бюджет] WHERE [КодКатегории] = ?", (cid,)); execute("DELETE FROM [Категория] WHERE [КодКатегории] = ?", (cid,)); flash("Категория удалена.", "ok")
    return redirect(url_for("categories"))

@app.route("/accounts", methods=["GET", "POST"])
def accounts():
    if request.method == "POST":
        f = request.form; name = (f.get("name") or "").strip()
        try:
            start = float((f.get("start") or "0").replace(",", ".").replace(" ", ""))
            if not name or f.get("type") not in ACCOUNT_TYPES: raise ValueError
        except ValueError: flash("Заполните название, тип и начальный остаток.", "err")
        else:
            if f.get("id"): execute("UPDATE [Счёт] SET [Название]=?, [Тип]=?, [НачальныйОстаток]=? WHERE [КодСчёта]=?", (name, f["type"], start, int(f["id"]))); flash("Счёт изменён.", "ok")
            else: execute("INSERT INTO [Счёт] ([Название],[Тип],[НачальныйОстаток]) VALUES (?,?,?)", (name, f["type"], start)); flash("Счёт добавлен.", "ok")
        return redirect(url_for("accounts"))
    rows = query("""SELECT s.*, COALESCE((SELECT SUM([Сумма]) FROM [Доход] WHERE [КодСчёта] = s.[КодСчёта]), 0) AS [Доходы],
                    COALESCE((SELECT SUM([Сумма]) FROM [Расход] WHERE [КодСчёта] = s.[КодСчёта]), 0) AS [Расходы] FROM [Счёт] AS s ORDER BY s.[КодСчёта]""")
    for r in rows: r["Баланс"] = r["НачальныйОстаток"] + r["Доходы"] - r["Расходы"]
    return render_template("accounts.html", rows=rows, total=sum(r["Баланс"] for r in rows))

@app.post("/accounts/<int:sid>/delete")
def account_delete(sid):
    if scalar("SELECT COUNT(*) FROM [Расход] WHERE [КодСчёта] = ?", (sid,)) or scalar("SELECT COUNT(*) FROM [Доход] WHERE [КодСчёта] = ?", (sid,)):
        flash("Нельзя удалить: по счёту есть операции.", "err")
    else: execute("DELETE FROM [Счёт] WHERE [КодСчёта] = ?", (sid,)); flash("Счёт удалён.", "ok")
    return redirect(url_for("accounts"))

# ---------- бюджеты ----------
@app.route("/budgets", methods=["GET", "POST"])
def budgets():
    if request.method == "POST":
        try:
            m = request.form["m"]; dt.date.fromisoformat(m + "-01"); cat = int(request.form["cat"]); limit = parse_amount(request.form["limit"])
        except (ValueError, KeyError): flash("Укажите категорию и лимит больше нуля.", "err"); return redirect(url_for("budgets"))
        if query_one("SELECT 1 FROM [Бюджет] WHERE [Месяц] = ? AND [КодКатегории] = ?", (m, cat)):
            execute("UPDATE [Бюджет] SET [Лимит] = ? WHERE [Месяц] = ? AND [КодКатегории] = ?", (limit, m, cat)); flash("Лимит обновлён.", "ok")
        else:
            execute("INSERT INTO [Бюджет] ([Месяц],[Лимит],[КодКатегории]) VALUES (?,?,?)", (m, limit, cat)); flash("Лимит добавлен.", "ok")
        return redirect(url_for("budgets", m=m))
    m, months = pick_month(request.args.get("m"))
    rows = query("""SELECT b.[КодБюджета], k.[Название], b.[Лимит], COALESCE((SELECT SUM(r.[Сумма]) FROM [Расход] AS r WHERE r.[КодКатегории] = b.[КодКатегории]
                    AND substr(r.[Дата], 1, 7) = b.[Месяц]), 0) AS [Потрачено] FROM [Бюджет] AS b JOIN [Категория] AS k ON b.[КодКатегории] = k.[КодКатегории]
                    WHERE b.[Месяц] = ? ORDER BY k.[Название]""", (m,))
    for r in rows: r["Процент"] = round(r["Потрачено"] * 100 / r["Лимит"])
    return render_template("budgets.html", rows=rows, m=m, months=months, cats=query("SELECT * FROM [Категория] ORDER BY [Название]"))

@app.post("/budgets/<int:bid>/delete")
def budget_delete(bid):
    b = query_one("SELECT [Месяц] FROM [Бюджет] WHERE [КодБюджета] = ?", (bid,))
    if not b: abort(404)
    execute("DELETE FROM [Бюджет] WHERE [КодБюджета] = ?", (bid,)); flash("Лимит удалён.", "ok")
    return redirect(url_for("budgets", m=b["Месяц"]))

# ---------- отчёты ----------
@app.route("/reports")
def reports():
    by_month = query("""SELECT m, SUM(i) AS [Доходы], SUM(e) AS [Расходы] FROM (
        SELECT substr([Дата], 1, 7) AS m, [Сумма] AS i, 0 AS e FROM [Доход] UNION ALL SELECT substr([Дата], 1, 7), 0, [Сумма] FROM [Расход])
        GROUP BY m ORDER BY m DESC""")
    by_cat = query("""SELECT k.[Название], COUNT(*) AS [Записей], SUM(r.[Сумма]) AS [Всего], AVG(r.[Сумма]) AS [Средний]
                      FROM [Расход] AS r JOIN [Категория] AS k ON r.[КодКатегории] = k.[КодКатегории] GROUP BY k.[Название] ORDER BY SUM(r.[Сумма]) DESC""")
    top = query("""SELECT r.[Дата], r.[Сумма], r.[Описание], k.[Название] AS [Категория] FROM [Расход] AS r JOIN [Категория] AS k ON r.[КодКатегории] = k.[КодКатегории]
                   ORDER BY r.[Сумма] DESC LIMIT 5""")
    all_spent = sum(c["Всего"] for c in by_cat) or 1
    return render_template("reports.html", by_month=by_month, by_cat=by_cat, top=top, all_spent=all_spent)

if __name__ == "__main__":
    app.run(debug=True, port=5000)
