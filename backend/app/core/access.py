"""Тестке қолжетімділікті тексеру: иесі немесе тест бөлісілген пайдаланушы."""
from typing import Optional
from sqlalchemy import or_
from sqlalchemy.orm import Session
from app.models.models import Test, TestShare, User


def accessible_tests_query(db: Session, user: User):
    """Пайдаланушы тапсыра алатын тесттер: өзі құрғандары + оған бөлісілгендері."""
    shared_ids = db.query(TestShare.test_id).filter(TestShare.user_id == user.user_id)
    return db.query(Test).filter(or_(Test.user_id == user.user_id, Test.test_id.in_(shared_ids)))


def get_accessible_test(db: Session, test_id: int, user: User) -> Optional[Test]:
    return accessible_tests_query(db, user).filter(Test.test_id == test_id).first()
