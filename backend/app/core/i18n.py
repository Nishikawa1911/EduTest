"""Backend хабарламаларының үш тілдегі каталогы (kk / ru / en).

Тіл `Accept-Language` тақырыбынан (frontend интерфейс тіліне қарай жібереді) анықталады.
Қателер `{"code": ..., "message": ...}` құрылымымен қайтарылады.
"""
from typing import Any, Dict
from fastapi import HTTPException, Request

SUPPORTED_LANGS = ("kk", "ru", "en")
DEFAULT_LANG = "kk"

MESSAGES: Dict[str, Dict[str, str]] = {
    # ---- Авторизация
    "email_taken": {
        "kk": "Бұл электрондық пошта бұрын тіркелген.",
        "ru": "Этот адрес электронной почты уже зарегистрирован.",
        "en": "This email address is already registered.",
    },
    "email_in_use": {
        "kk": "Бұл электрондық пошта бос емес.",
        "ru": "Этот адрес электронной почты уже занят.",
        "en": "This email address is already in use.",
    },
    "bad_credentials": {
        "kk": "Электрондық пошта немесе құпиясөз қате.",
        "ru": "Неверный адрес электронной почты или пароль.",
        "en": "Incorrect email or password.",
    },
    "session_expired": {
        "kk": "Сессия мерзімі аяқталды. Қайта кіріңіз.",
        "ru": "Срок сессии истёк. Войдите снова.",
        "en": "Your session has expired. Please sign in again.",
    },
    "token_invalid": {
        "kk": "Авторизация токені жарамсыз.",
        "ru": "Токен авторизации недействителен.",
        "en": "The authorization token is invalid.",
    },
    "user_unidentified": {
        "kk": "Пайдаланушы анықталмады.",
        "ru": "Пользователь не определён.",
        "en": "The user could not be identified.",
    },
    "user_not_found": {
        "kk": "Пайдаланушы табылмады.",
        "ru": "Пользователь не найден.",
        "en": "User not found.",
    },
    "validation_error": {
        "kk": "Енгізілген деректер дұрыс емес. Өрістерді тексеріңіз.",
        "ru": "Введены некорректные данные. Проверьте поля формы.",
        "en": "The submitted data is invalid. Please check the form fields.",
    },
    # ---- Материалдар
    "file_name_empty": {
        "kk": "Файл атауы бос.",
        "ru": "Имя файла пустое.",
        "en": "The file name is empty.",
    },
    "file_type_not_allowed": {
        "kk": "Тек PDF, DOCX, PPTX және TXT форматтарына рұқсат етілген.",
        "ru": "Разрешены только форматы PDF, DOCX, PPTX и TXT.",
        "en": "Only PDF, DOCX, PPTX and TXT files are allowed.",
    },
    "file_too_large": {
        "kk": "Файл көлемі {mb} МБ-тан асады. Файлды кішірейтіп, қайта жүктеңіз.",
        "ru": "Размер файла превышает {mb} МБ. Уменьшите файл и загрузите снова.",
        "en": "The file is larger than {mb} MB. Please reduce its size and upload again.",
    },
    "file_mime_mismatch": {
        "kk": "Файл мазмұны көрсетілген форматқа сәйкес келмейді (MIME/қолтаңба тексерісі өтпеді).",
        "ru": "Содержимое файла не соответствует заявленному формату (проверка MIME/сигнатуры не пройдена).",
        "en": "The file content does not match its declared format (MIME/signature check failed).",
    },
    "file_read_error": {
        "kk": "Файл мазмұнын оқу кезінде қате шықты: {err}",
        "ru": "Ошибка при чтении содержимого файла: {err}",
        "en": "An error occurred while reading the file: {err}",
    },
    "file_no_text": {
        "kk": "Файлда оқылатын мәтіндік қабат табылмады (кемінде 20 таңба болуы керек).",
        "ru": "В файле не найден читаемый текстовый слой (должно быть не менее 20 символов).",
        "en": "No readable text layer was found in the file (at least 20 characters are required).",
    },
    "material_not_found": {
        "kk": "Таңдалған оқу материалы табылмады.",
        "ru": "Выбранный учебный материал не найден.",
        "en": "The selected study material was not found.",
    },
    # ---- Тесттер
    "test_not_found": {
        "kk": "Тест табылмады.",
        "ru": "Тест не найден.",
        "en": "Test not found.",
    },
    "result_not_found": {
        "kk": "Нәтиже табылмады.",
        "ru": "Результат не найден.",
        "en": "Result not found.",
    },
    "test_empty": {
        "kk": "Тестте кемінде бір сұрақ болуы керек.",
        "ru": "В тесте должен быть хотя бы один вопрос.",
        "en": "The test must contain at least one question.",
    },
    "question_text_empty": {
        "kk": "{n}-сұрақтың мәтіні бос.",
        "ru": "Текст вопроса №{n} пуст.",
        "en": "Question {n} has no text.",
    },
    "question_need_correct": {
        "kk": "{n}-сұрақта кемінде бір дұрыс жауап белгіленуі керек.",
        "ru": "В вопросе №{n} должен быть отмечен хотя бы один правильный ответ.",
        "en": "Question {n} must have at least one correct answer marked.",
    },
    "question_single_one_correct": {
        "kk": "{n}-сұрақта (бір дұрыс жауап) тек бір дұрыс жауап болуы керек.",
        "ru": "В вопросе №{n} (один правильный ответ) должен быть ровно один правильный ответ.",
        "en": "Question {n} (single choice) must have exactly one correct answer.",
    },
    "question_need_options": {
        "kk": "{n}-сұрақта кемінде 2 жауап нұсқасы болуы керек.",
        "ru": "В вопросе №{n} должно быть не менее 2 вариантов ответа.",
        "en": "Question {n} must have at least 2 answer options.",
    },
    # ---- Бөлісу / экспорт / импорт
    "share_user_not_found": {
        "kk": "Бұл электрондық поштамен тіркелген пайдаланушы табылмады.",
        "ru": "Пользователь с таким адресом электронной почты не найден.",
        "en": "No registered user with this email address was found.",
    },
    "share_self": {
        "kk": "Тестті өзіңізге бөлісу мүмкін емес.",
        "ru": "Нельзя поделиться тестом с самим собой.",
        "en": "You cannot share a test with yourself.",
    },
    "share_exists": {
        "kk": "Бұл пайдаланушыда тестке қолжетімділік бұрыннан бар.",
        "ru": "У этого пользователя уже есть доступ к тесту.",
        "en": "This user already has access to the test.",
    },
    "share_not_found": {
        "kk": "Қолжетімділік табылмады.",
        "ru": "Доступ не найден.",
        "en": "Access entry not found.",
    },
    "import_invalid_file": {
        "kk": "Импорт файлы жарамсыз. EduTest-тен экспортталған .json файлын таңдаңыз.",
        "ru": "Недопустимый файл импорта. Выберите .json файл, экспортированный из EduTest.",
        "en": "Invalid import file. Choose a .json file exported from EduTest.",
    },
    "import_too_large": {
        "kk": "Импорт файлы тым үлкен (ең көбі 2 МБ).",
        "ru": "Файл импорта слишком большой (максимум 2 МБ).",
        "en": "The import file is too large (2 MB max).",
    },
    # ---- AI генерация
    "topic_not_found": {
        "kk": "Таңдалған тақырып жүктелген материалдан табылмады. Басқа тақырып таңдаңыз.",
        "ru": "Выбранная тема не найдена в загруженном материале. Выберите другую тему.",
        "en": "The selected topic was not found in the uploaded material. Please choose another topic.",
    },
    "ai_unavailable": {
        "kk": "AI сервисі қазір қол жетімсіз (3 рет қайталанды). Бірнеше минуттан кейін қайталап көріңіз.",
        "ru": "AI-сервис сейчас недоступен (выполнено 3 повторные попытки). Повторите попытку через несколько минут.",
        "en": "The AI service is currently unavailable (retried 3 times). Please try again in a few minutes.",
    },
    "material_too_short": {
        "kk": "Материалдан тест құрастыруға жеткілікті мазмұн табылмады. Мәтіні толығырақ файл жүктеңіз.",
        "ru": "В материале недостаточно содержания для составления теста. Загрузите файл с более полным текстом.",
        "en": "The material does not contain enough content to build a test. Please upload a fuller document.",
    },
    "generation_failed": {
        "kk": "Тест генерациясы кезінде қате шықты. Қайталап көріңіз.",
        "ru": "Ошибка при генерации теста. Повторите попытку.",
        "en": "An error occurred while generating the test. Please try again.",
    },
    "ai_fallback": {
        "kk": "AI сервисі жауап бермегендіктен, тест офлайн қозғалтқышпен құрастырылды.",
        "ru": "AI-сервис не ответил, поэтому тест составлен встроенным офлайн-механизмом.",
        "en": "The AI service did not respond, so the test was created with the built-in offline engine.",
    },
    "content_language": {
        "kk": "Офлайн режимде сұрақтар мазмұны материал тілінде қалады (нұсқаулар таңдалған тілде). Толық аударым үшін AI кілтін қосыңыз.",
        "ru": "В офлайн-режиме содержание вопросов остаётся на языке материала (формулировки — на выбранном языке). Для полного перевода подключите AI-ключ.",
        "en": "In offline mode the question content stays in the material's language (wording follows the chosen language). Add an AI key for full translation.",
    },
    "job_not_found": {
        "kk": "Генерация тапсырмасы табылмады.",
        "ru": "Задача генерации не найдена.",
        "en": "Generation job not found.",
    },
    "fewer_questions": {
        "kk": "Материалда сұрақ құрастыруға жеткілікті ақпарат болмағандықтан, сұрақ саны азайтылды.",
        "ru": "В материале недостаточно информации, поэтому количество вопросов уменьшено.",
        "en": "The material did not contain enough information, so fewer questions were created.",
    },
    # ---- Аватар
    "avatar_type_not_allowed": {
        "kk": "Аватар үшін тек JPG, JPEG, PNG немесе WEBP форматы рұқсат етілген.",
        "ru": "Для аватара разрешены только форматы JPG, JPEG, PNG или WEBP.",
        "en": "Only JPG, JPEG, PNG or WEBP images are allowed for the avatar.",
    },
    "avatar_too_large": {
        "kk": "Аватар көлемі {mb} МБ-тан аспауы керек.",
        "ru": "Размер аватара не должен превышать {mb} МБ.",
        "en": "The avatar must not be larger than {mb} MB.",
    },
    "avatar_invalid_image": {
        "kk": "Файл жарамды сурет емес (мазмұны таңдалған форматқа сәйкес келмейді).",
        "ru": "Файл не является допустимым изображением (содержимое не соответствует формату).",
        "en": "The file is not a valid image (its content does not match the format).",
    },
}


def get_lang(request: Request) -> str:
    """Accept-Language тақырыбынан қолдау көрсетілетін тілді анықтайды."""
    header = request.headers.get("accept-language", "")
    for part in header.split(","):
        tag = part.split(";")[0].strip().lower()[:2]
        if tag in SUPPORTED_LANGS:
            return tag
    return DEFAULT_LANG


def msg(key: str, lang: str = DEFAULT_LANG, **params: Any) -> str:
    entry = MESSAGES.get(key)
    if not entry:
        return key
    text = entry.get(lang) or entry[DEFAULT_LANG]
    return text.format(**params) if params else text


class ApiError(HTTPException):
    """Локализацияланған қате: detail = {code, message}."""

    def __init__(self, status_code: int, key: str, lang: str = DEFAULT_LANG, **params: Any):
        super().__init__(
            status_code=status_code,
            detail={"code": key, "message": msg(key, lang, **params)},
        )
