from decimal import Decimal
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.security import hash_password
from app.models.models import (
    User,
    Material,
    Test,
    Question,
    Answer,
    TestResult,
    UserAnswer,
    History,
)


def seed_initial_data(db: Session) -> None:
    """Егер деректер базасы бос болса, прототиптерге сәйкес бастапқы демо деректерді жазады."""
    existing = db.query(User).filter(User.email == "adilet.kairatuly@edu.kz").first()
    if existing:
        return

    user = User(
        full_name="Әділет Қайратұлы",
        email="adilet.kairatuly@edu.kz",
        password_hash=hash_password(settings.SEED_DEMO_PASSWORD or "password123"),
        role="student",
        interface_lang="kk",
    )
    db.add(user)
    db.flush()

    m1 = Material(
        user_id=user.user_id,
        file_name="Derekter_bazasy_SQL.docx",
        file_type="DOCX",
        file_size=1153433,
        storage_path="demo_derekter_bazasy.docx",
        extracted_text=(
            "[Бет 1]\nРеляциялық деректер базасы кестелерден (қатынастардан) тұрады. "
            "Кесте жазбасын бірегей анықтайтын өріс Бастапқы кілт (Primary Key) деп аталады. "
            "Сыртқы кілт (Foreign Key) екі кесте арасындағы байланысты орнатады.\n\n"
            "[Бет 2]\nДеректер базасын нормалаудың үшінші нормалды формасы (3NF) кілтсіз атрибуттардың "
            "бастапқы кілтке транзитивті тәуелділігін жоюды талап етеді. "
            "SQL тілінде SELECT операторы деректерді таңдау үшін, ал DELETE операторы жою үшін қолданылады. "
            "Транзакцияның ACID қасиеттері: Атомарлық, Жүйелілік, Оқшаулау, Тұрақтылық."
        ),
    )
    m2 = Material(
        user_id=user.user_id,
        file_name="Zhasandy_intellekt_daris.pptx",
        file_type="PPTX",
        file_size=6081740,
        storage_path="demo_nlp.pptx",
        extracted_text=(
            "[Слайд 1]\nТабиғи тілді өңдеу (NLP) — адам тіліндегі мәтінді компьютерлердің түсінуіне "
            "және жасауына арналған жасанды интеллект саласы.\n\n"
            "[Слайд 2]\nТокенизация — мәтінді сөздер мен сөйлемдерге бөлу кезеңі. "
            "Қазақ тілі жалғамалы (агглютинативті) тіл болғандықтан морфологиялық талдау ерекше рөл атқарады."
        ),
    )
    db.add_all([m1, m2])
    db.flush()

    # Тест 1: Реляциялық деректер базасы және SQL
    t1 = Test(
        user_id=user.user_id,
        material_id=m1.material_id,
        title="Реляциялық деректер базасы және SQL",
        difficulty="medium",
        language="kk",
        question_count=4,
        time_limit_min=15,
    )
    db.add(t1)
    db.flush()

    q1 = Question(
        test_id=t1.test_id,
        question_text="Кесте жазбасын бірегей анықтайтын өріс қалай аталады?",
        question_type="single",
        order_no=1,
        points=1,
        source_fragment="[Бет 1] Кесте жазбасын бірегей анықтайтын өріс Бастапқы кілт (Primary Key) деп аталады.",
        explanation="Бастапқы кілт (Primary Key) кестедегі әр жолды бірегей түрде анықтайды.",
    )
    q2 = Question(
        test_id=t1.test_id,
        question_text="SQL тілінде SELECT операторы кестеден деректерді жою үшін қолданылады.",
        question_type="true_false",
        order_no=2,
        points=1,
        source_fragment="[Бет 2] SQL тілінде SELECT операторы деректерді таңдау үшін, ал DELETE операторы жою үшін қолданылады.",
        explanation="SELECT деректерді таңдау (оқу) үшін қолданылады, жою үшін DELETE қолданылады.",
    )
    q3 = Question(
        test_id=t1.test_id,
        question_text="Деректер базасын нормалаудың үшінші нормалды формасы (3NF) қандай негізгі шартты талап етеді?",
        question_type="single",
        order_no=3,
        points=1,
        source_fragment="[Бет 2] Үшінші нормалды форма (3NF) кілтсіз атрибуттардың бастапқы кілтке транзитивті тәуелділігін жоюды талап етеді.",
        explanation="3NF транзитивті тәуелділіктерді жояды.",
    )
    q4 = Question(
        test_id=t1.test_id,
        question_text="Транзакцияның ACID қасиеттеріне қайсылары жатады? (бірнеше дұрыс жауап)",
        question_type="multiple",
        order_no=4,
        points=2,
        source_fragment="[Бет 2] Транзакцияның ACID қасиеттері: Атомарлық, Жүйелілік, Оқшаулау, Тұрақтылық.",
        explanation="ACID — Atomicity (Атомарлық), Consistency (Жүйелілік), Isolation (Оқшаулау), Durability (Тұрақтылық).",
    )
    db.add_all([q1, q2, q3, q4])
    db.flush()

    a1_1 = Answer(question_id=q1.question_id, answer_text="Бастапқы кілт (Primary Key)", is_correct=True)
    a1_2 = Answer(question_id=q1.question_id, answer_text="Сыртқы кілт (Foreign Key)", is_correct=False)
    a1_3 = Answer(question_id=q1.question_id, answer_text="Индекстік кесте (Index Table)", is_correct=False)
    a1_4 = Answer(question_id=q1.question_id, answer_text="Триггер (Trigger)", is_correct=False)

    a2_1 = Answer(question_id=q2.question_id, answer_text="Шын", is_correct=False)
    a2_2 = Answer(question_id=q2.question_id, answer_text="Жалған", is_correct=True)

    a3_1 = Answer(question_id=q3.question_id, answer_text="Барлық өрістер тек мәтіндік деректер типінде сақталуы керек", is_correct=False)
    a3_2 = Answer(question_id=q3.question_id, answer_text="Кілтсіз атрибуттардың бастапқы кілтке транзитивті тәуелділігін жою", is_correct=True)
    a3_3 = Answer(question_id=q3.question_id, answer_text="Кестедегі барлық сыртқы кілттерді алып тастау", is_correct=False)
    a3_4 = Answer(question_id=q3.question_id, answer_text="Бір ұяшықта бірнеше мәнді тізім түрінде сақтауға рұқсат беру", is_correct=False)

    a4_1 = Answer(question_id=q4.question_id, answer_text="Атомарлық (Atomicity)", is_correct=True)
    a4_2 = Answer(question_id=q4.question_id, answer_text="Оқшаулау (Isolation)", is_correct=True)
    a4_3 = Answer(question_id=q4.question_id, answer_text="Симметриялық (Symmetry)", is_correct=False)
    a4_4 = Answer(question_id=q4.question_id, answer_text="Тұрақтылық (Durability)", is_correct=True)

    db.add_all([a1_1, a1_2, a1_3, a1_4, a2_1, a2_2, a3_1, a3_2, a3_3, a3_4, a4_1, a4_2, a4_3, a4_4])
    db.flush()

    # Тест 2: Жасанды интеллект негіздері (NLP)
    t2 = Test(
        user_id=user.user_id,
        material_id=m2.material_id,
        title="Жасанды интеллект негіздері (NLP)",
        difficulty="easy",
        language="kk",
        question_count=2,
        time_limit_min=10,
    )
    db.add(t2)
    db.flush()

    nq1 = Question(
        test_id=t2.test_id,
        question_text="Мәтінді сөздер мен сөйлемдерге бөлу кезеңі қалай аталады?",
        question_type="single",
        order_no=1,
        points=1,
        source_fragment="[Слайд 2] Токенизация — мәтінді сөздер мен сөйлемдерге бөлу кезеңі.",
        explanation="Токенизация NLP жүйелерінің алғашқы кезеңі.",
    )
    nq2 = Question(
        test_id=t2.test_id,
        question_text="Қазақ тілі жалғамалы (агглютинативті) тілге жатады.",
        question_type="true_false",
        order_no=2,
        points=1,
        source_fragment="[Слайд 2] Қазақ тілі жалғамалы (агглютинативті) тіл болғандықтан морфологиялық талдау ерекше рөл атқарады.",
        explanation="Қазақ тілі — агглютинативті тіл.",
    )
    db.add_all([nq1, nq2])
    db.flush()

    db.add_all([
        Answer(question_id=nq1.question_id, answer_text="Токенизация", is_correct=True),
        Answer(question_id=nq1.question_id, answer_text="Компиляция", is_correct=False),
        Answer(question_id=nq1.question_id, answer_text="Архивтеу", is_correct=False),
        Answer(question_id=nq1.question_id, answer_text="Инкапсуляция", is_correct=False),
        Answer(question_id=nq2.question_id, answer_text="Шын", is_correct=True),
        Answer(question_id=nq2.question_id, answer_text="Жалған", is_correct=False),
    ])

    # Бастапқы нәтиже
    res = TestResult(
        user_id=user.user_id,
        test_id=t1.test_id,
        score=5,
        max_score=5,
        percent=Decimal("100.00"),
        duration_sec=245,
        ai_recommendation="Сіз «Реляциялық деректер базасы және SQL» тақырыбын өте жақсы меңгердіңіз (100.0%).",
    )
    db.add(res)
    db.flush()

    db.add_all([
        UserAnswer(result_id=res.result_id, question_id=q1.question_id, answer_id=a1_1.answer_id, is_correct=True, earned_points=1),
        UserAnswer(result_id=res.result_id, question_id=q2.question_id, answer_id=a2_2.answer_id, is_correct=True, earned_points=1),
        UserAnswer(result_id=res.result_id, question_id=q3.question_id, answer_id=a3_2.answer_id, is_correct=True, earned_points=1),
        UserAnswer(result_id=res.result_id, question_id=q4.question_id, answer_id=a4_1.answer_id, is_correct=True, earned_points=2),
    ])

    db.add_all([
        History(user_id=user.user_id, action="history.file_uploaded", details='{"type": "DOCX", "file": "Derekter_bazasy_SQL.docx"}'),
        History(user_id=user.user_id, action="history.ai_generated", details='{"title": "Реляциялық деректер базасы және SQL", "count": 4, "mode": "demo"}'),
        History(user_id=user.user_id, action="history.test_finished", details='{"title": "Реляциялық деректер базасы және SQL", "percent": 100, "score": 5, "max": 5}'),
    ])

    db.commit()
