import sqlglot
from sqlglot import exp
from sqlalchemy import text
from sqlalchemy.orm import Session

FORBIDDEN_KEYWORDS = {
    "insert", "update", "delete", "drop", "alter", "create",
    "truncate", "grant", "revoke", "copy", "call", "merge",
}


def validate_query(query: str) -> tuple[bool, str]:
    if not query or not query.strip():
        return False, "Пустой запрос"
    if len(query) > 2000:
        return False, "Запрос слишком длинный"

    lowered = query.lower()
    for kw in FORBIDDEN_KEYWORDS:
        if f" {kw} " in f" {lowered} " or lowered.startswith(kw):
            return False, f"Запрещённая операция: {kw.upper()}"

    try:
        parsed = sqlglot.parse_one(query, dialect="postgres")
    except Exception as e:
        return False, f"Синтаксическая ошибка SQL: {e}"

    if not isinstance(parsed, (exp.Select, exp.Union)):
        return False, "Разрешены только SELECT-запросы"

    return True, "OK"


def style_warnings(query: str) -> list[str]:
    warnings = []
    lowered = query.lower()
    if "select *" in lowered.replace("\n", " "):
        warnings.append("Используется SELECT * — лучше перечислить нужные колонки")
    if "cross join" in lowered or ("from" in lowered and "," in lowered and "join" not in lowered):
        warnings.append("Возможно декартово произведение — проверьте JOIN-условия")
    if lowered.count("select") > 2:
        warnings.append("Много подзапросов — возможно, стоит использовать JOIN")
    return warnings


def run_query(db: Session, query: str, timeout_ms: int = 5000) -> list[dict]:
    try:
        db.execute(text(f"SET LOCAL statement_timeout = {timeout_ms}"))
        db.execute(text("SET TRANSACTION READ ONLY"))
        result = db.execute(text(query))
        return [dict(r._mapping) for r in result.fetchall()]
    except Exception as e:
        raise RuntimeError(f"Ошибка выполнения запроса: {e}")


def compare_results(user_result: list[dict], expected_result: list[dict]) -> bool:
    def norm(rows):
        return sorted(
            [tuple(sorted((str(k), str(v)) for k, v in row.items())) for row in rows]
        )
    return norm(user_result) == norm(expected_result)
