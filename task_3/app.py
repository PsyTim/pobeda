from flask import Flask, jsonify, request
import sqlite3
from contextlib import closing

from flask_cors import CORS

app = Flask(__name__, static_folder=".")
# чтобы работало из file:/
CORS(app)

DATABASE = "users.db"


def get_db_connection():
    """Создает соединение с базой данных"""
    conn = sqlite3.connect(DATABASE)
    conn.row_factory = sqlite3.Row
    return conn


def create_tables():
    """Создает таблицы, если они не существуют"""
    with closing(get_db_connection()) as conn:
        conn.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                email TEXT UNIQUE NOT NULL
            )
        """
        )
        conn.commit()


def add_sample_users():
    """Добавляет тестовых пользователей"""
    users = [
        ("Иван Иванов", "ivan@example.com"),
        ("Петр Петров", "petr@example.com"),
        ("Анна Сидорова", "anna@example.com"),
        ("Мария Смирнова", "maria@example.com"),
    ]

    with closing(get_db_connection()) as conn:
        for name, email in users:
            try:
                conn.execute(
                    "INSERT INTO users (name, email) VALUES (?, ?)", (name, email)
                )
            except sqlite3.IntegrityError:
                # Пропускаем, если пользователь уже существует
                pass
        conn.commit()


# Инициализация базы данных при запуске
with app.app_context():
    create_tables()
    add_sample_users()


@app.route("/")
def home():
    return app.send_static_file("index.html")


@app.route("/users", methods=["GET"])
def get_users():
    """Возвращает список всех пользователей"""
    try:
        with closing(get_db_connection()) as conn:
            users = conn.execute("SELECT * FROM users").fetchall()

        result = []
        for user in users:
            result.append(
                {"id": user["id"], "name": user["name"], "email": user["email"]}
            )

        return jsonify({"status": "success", "data": result, "count": len(result)}), 200

    except sqlite3.Error as e:
        return jsonify({"status": "error", "message": f"Database error: {str(e)}"}), 500


@app.route("/users/<int:user_id>", methods=["GET"])
def get_user(user_id):
    """Возвращает пользователя по ID"""
    try:
        with closing(get_db_connection()) as conn:
            user = conn.execute(
                "SELECT * FROM users WHERE id = ?", (user_id,)
            ).fetchone()

        if user is None:
            return (
                jsonify(
                    {"status": "error", "message": f"User with id {user_id} not found"}
                ),
                404,
            )

        return (
            jsonify(
                {
                    "status": "success",
                    "data": {
                        "id": user["id"],
                        "name": user["name"],
                        "email": user["email"],
                    },
                }
            ),
            200,
        )

    except sqlite3.Error as e:
        return jsonify({"status": "error", "message": f"Database error: {str(e)}"}), 500


@app.route("/users", methods=["POST"])
def create_user():
    """Создаёт нового пользователя"""
    data = request.get_json()
    if not data:
        return jsonify({"status": "error", "message": "No input data provided"}), 400

    name = data.get("name")
    email = data.get("email")

    if not name or not email:
        return (
            jsonify({"status": "error", "message": "Name and email are required"}),
            400,
        )

    try:
        with closing(get_db_connection()) as conn:
            cursor = conn.execute(
                "INSERT INTO users (name, email) VALUES (?, ?)", (name, email)
            )
            conn.commit()
            user_id = cursor.lastrowid

            return (
                jsonify(
                    {
                        "status": "success",
                        "data": {"id": user_id, "name": name, "email": email},
                    }
                ),
                201,
            )
    except sqlite3.IntegrityError:
        return (
            jsonify({"status": "error", "message": "Уже есть Email already exists"}),
            409,
        )
    except sqlite3.Error as e:
        return jsonify({"status": "error", "message": f"Database error: {str(e)}"}), 500


@app.errorhandler(404)
def not_found(error):
    """Обработчик 404 ошибки"""
    return jsonify({"status": "error", "message": "Resource not found"}), 404


@app.errorhandler(500)
def internal_error(error):
    """Обработчик 500 ошибки"""
    return jsonify({"status": "error", "message": "Internal server error"}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
