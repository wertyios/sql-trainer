from app.database import Base, engine, SessionLocal
from app.models import Task

Base.metadata.create_all(bind=engine)

SAMPLE_TASKS = [
    {
        "title": "Все пользователи старше 18",
        "description": "Выведите id и name всех пользователей старше 18 лет.",
        "schema_sql": "CREATE TABLE users_demo (id INT, name TEXT, age INT);",
        "seed_sql": (
            "INSERT INTO users_demo VALUES "
            "(1,'Anna',25),(2,'Boris',17),(3,'Vera',30),(4,'Gleb',15);"
        ),
        "expected_sql": "SELECT id, name FROM users_demo WHERE age > 18 ORDER BY id;",
        "difficulty": "easy",
    },
    {
        "title": "JOIN заказов и клиентов",
        "description": "Выведите имя клиента и сумму его заказа, отсортировав по сумме по убыванию.",
        "schema_sql": (
            "CREATE TABLE clients (id INT, name TEXT);"
            "CREATE TABLE orders (id INT, client_id INT, amount INT);"
        ),
        "seed_sql": (
            "INSERT INTO clients VALUES (1,'A'),(2,'B'),(3,'C');"
            "INSERT INTO orders VALUES (1,1,100),(2,2,250),(3,1,50);"
        ),
        "expected_sql": (
            "SELECT c.name, o.amount FROM clients c "
            "JOIN orders o ON o.client_id = c.id ORDER BY o.amount DESC;"
        ),
        "difficulty": "medium",
    },
]


def seed():
    db = SessionLocal()
    try:
        if db.query(Task).count() == 0:
            for t in SAMPLE_TASKS:
                db.add(Task(**t))
            db.commit()
            print("Задачи добавлены.")
        else:
            print("Задачи уже есть.")
    finally:
        db.close()


if __name__ == "__main__":
    seed()
