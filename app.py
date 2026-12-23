from decimal import Decimal, InvalidOperation

from flask import Flask, abort, redirect, render_template_string, request
from flask_sqlalchemy import SQLAlchemy

app = Flask(__name__)
app.config["SQLALCHEMY_DATABASE_URI"] = "sqlite:///expenses.db"
db = SQLAlchemy(app)


class Expense(db.Model):
    id = db.Column(db.Integer, primary_key=True)
    title = db.Column(db.String(100), nullable=False)
    amount = db.Column(db.Numeric(10, 2), nullable=False)


with app.app_context():
    db.create_all()

PAGE = """
<!doctype html>
<meta charset="utf-8">
<title>Расходы</title>
<h1>Расходы</h1>
<form method="post">
  <input name="title" placeholder="На что" maxlength="100" required>
  <input name="amount" type="number" step="0.01" min="0.01" max="99999999" placeholder="Сумма" required>
  <button>Добавить</button>
</form>
<ul>
  {% for e in expenses %}
  <li>
    {{ e.title }}: {{ e.amount }}
    <form method="post" action="{{ url_for('delete', expense_id=e.id) }}" style="display:inline">
      <button>Удалить</button>
    </form>
  </li>
  {% endfor %}
</ul>
<p>Итого: {{ total }}</p>
"""


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        title = request.form.get("title", "").strip()
        try:
            amount = Decimal(request.form.get("amount", ""))
        except InvalidOperation:
            abort(400)
        if not title or len(title) > 100 or not amount.is_finite() or not 0 < amount <= 99999999:
            abort(400)
        db.session.add(Expense(title=title, amount=amount))
        db.session.commit()
        return redirect("/")
    expenses = db.session.execute(db.select(Expense)).scalars().all()
    total = sum(e.amount for e in expenses)
    return render_template_string(PAGE, expenses=expenses, total=total)


@app.post("/delete/<int:expense_id>")
def delete(expense_id):
    db.session.delete(db.get_or_404(Expense, expense_id))
    db.session.commit()
    return redirect("/")


if __name__ == "__main__":
    app.run(debug=True)
