from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from sqlalchemy import text
from app.database import get_db
from app.models import Task, Submission, User
from app.schemas import TaskResponse, SubmitRequest, SubmitResponse
from app.deps import get_current_user
from app.sql_checker import (
    validate_query,
    style_warnings,
    run_query,
    compare_results,
)

router = APIRouter(prefix="/tasks", tags=["tasks"])


@router.get("", response_model=list[TaskResponse])
def list_tasks(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Task).all()


@router.get("/{task_id}", response_model=TaskResponse)
def get_task(task_id: int, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")
    return task


@router.post("/{task_id}/submit", response_model=SubmitResponse)
def submit(
    task_id: int,
    payload: SubmitRequest,
    db: Session = Depends(get_db),
    user: User = Depends(get_current_user),
):
    task = db.query(Task).filter(Task.id == task_id).first()
    if not task:
        raise HTTPException(status_code=404, detail="Задача не найдена")

    ok, msg = validate_query(payload.query)
    if not ok:
        submission = Submission(
            user_id=user.id,
            task_id=task.id,
            query_text=payload.query,
            is_correct=False,
            feedback=msg,
        )
        db.add(submission)
        db.commit()
        raise HTTPException(status_code=400, detail=msg)

    schema_name = f"task_{task_id}"
    try:
        db.execute(text(f"DROP SCHEMA IF EXISTS {schema_name} CASCADE"))
        db.execute(text(f"CREATE SCHEMA {schema_name}"))
        db.execute(text(f"SET search_path TO {schema_name}"))
        db.execute(text(task.schema_sql))
        db.execute(text(task.seed_sql))

        user_rows = run_query(db, payload.query)
        expected_rows = run_query(db, task.expected_sql)
        is_correct = compare_results(user_rows, expected_rows)
    except RuntimeError as e:
        db.rollback()
        db.execute(text("SET search_path TO public"))
        submission = Submission(
            user_id=user.id,
            task_id=task.id,
            query_text=payload.query,
            is_correct=False,
            feedback=str(e),
        )
        db.add(submission)
        db.commit()
        raise HTTPException(status_code=400, detail=str(e))
    finally:
        db.execute(text("SET search_path TO public"))
        db.commit()

    warnings = style_warnings(payload.query)
    if is_correct:
        feedback = "Результат верный!"
        if warnings:
            feedback += " Замечания по стилю: " + "; ".join(warnings)
    else:
        feedback = "Результат не совпадает с ожидаемым."
        if warnings:
            feedback += " " + "; ".join(warnings)

    submission = Submission(
        user_id=user.id,
        task_id=task.id,
        query_text=payload.query,
        is_correct=is_correct,
        feedback=feedback,
    )
    db.add(submission)
    db.commit()

    return SubmitResponse(
        is_correct=is_correct,
        feedback=feedback,
        user_result=user_rows[:20],
        expected_result=expected_rows[:20],
    )
