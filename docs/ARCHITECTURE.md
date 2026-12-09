# AI Quiz Generator — Жүйе архитектурасы

## 1. Үш деңгейлі архитектура
1. **Клиент деңгейі (Frontend)**: React 18 + TypeScript + Vite (`Minimal Soft AI` дизайн жүйесі: фон `#F8F8FC`, негізгі түс `#8B7CF6`, мәтін `#252538`, `Inter` қаріпі).
2. **Сервер деңгейі (Backend)**: Python 3.11 + FastAPI, REST API + JWT (`PyJWT`) + `bcrypt`, SQLAlchemy ORM + Alembic.
3. **Деректер деңгейі (Database)**: PostgreSQL (8 кесте, 3NF) + файл қоймасы (`backend/app/uploads/`) + сыртқы AI API (Gemini / OpenAI) немесе Demo режимі.

## 2. 10 логикалық модуль (`backend/app/modules/`)
1. `auth` — Тіркелу, кіру, JWT токен беру, bcrypt хэштеу.
2. `profile` — Пайдаланушы профилі, жеке статистика, профиль/құпиясөз жаңарту.
3. `dashboard` — Негізгі көрсеткіштер, соңғы тесттер және соңғы әрекеттер.
4. `materials` — PDF (PyMuPDF), DOCX (python-docx), PPTX (python-pptx), TXT файлдарын жүктеу (<= 25 МБ) және мәтін шығару.
5. `ai_generator` — Мәтінді сегменттеу, AI промпт құрастыру, JSON схемасын тексеру, 3 рет қайталау, Demo fallback.
6. `test_editor` — Сұрақтарды қосу, өңдеу, өшіру, ретін өзгерту, қайта пайдалану.
7. `testing` — Таймермен тест тапсыру, жауаптарды тексеру (бір/бірнеше/шын-жалған/ашық сұрақ).
8. `results` — Балл, пайыз, дұрыс/қате талдау, AI ұсынысы, жалпы статистика.
9. `pdf_report` — ReportLab + DejaVuSans (қазақ әріптерін толық қолдау) арқылы PDF есеп генерациялау.
10. `history_settings` — Әрекеттер журналы (History) және аккаунт баптаулары.
