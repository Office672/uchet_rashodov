# УЧЁТ РАСХОДОВ
Веб-сервис на Flask с базой данных SQLite

## ФАЙЛЫ
app.py          - сайт (Flask)
db.py           - работа с базой данных
init_db.py      - создаёт базу заново (таблицы + тестовые данные)
expenses.db     - база SQLite, создаётся при первом запуске init_db.py
run.bat         - запуск
templates, static - страницы и оформление
data_files      - схема базы (schema.sql), данные (demo_data.sql, csv), gen_data.py

## ЗАПУСК
Нужен Python

pip install -r requirements.txt
python init_db.py
python app.py
