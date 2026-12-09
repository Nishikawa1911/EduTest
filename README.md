# AI Quiz Generator (EduTest) — Цифрлық білім беру платформасы

Оқу материалдары (PDF, DOCX, PPTX, TXT) негізінде жасанды интеллект көмегімен тест тапсырмаларын автоматты түрде құрастыратын толыққанды веб-платформа.

---

## 1. Жобаның технологиялық стегі
- **Frontend:** React 18, TypeScript, Vite, React Router, Axios, Lucide Icons
- **Backend:** Python 3.11+, FastAPI, SQLAlchemy ORM, Alembic, PyJWT, bcrypt
- **Деректер базасы:** PostgreSQL 15/16 (8 кесте, 3NF)
- **Файл талдау:** PyMuPDF (PDF), python-docx (DOCX), python-pptx (PPTX), TXT
- **PDF есеп:** ReportLab (DejaVuSans қазақша шрифт қолдауымен)
- **AI интеграциясы:** Google Gemini API, OpenAI API немесе Demo режимі

---

## 2. Visual Studio Code арқылы нөлден бастап іске қосу алгоритмі

### 2.1. Жобаны ашу
1. `EduTest.zip` архивін компьютерге жүктеп, қалаған папкаға шығарыңыз (мысалы, `C:\Projects\EduTest` немесе `~/Projects/EduTest`).
2. **Visual Studio Code** бағдарламасын ашыңыз.
3. Мәзірден **File → Open Folder...** таңдап, `EduTest` папкасын ашыңыз.

### 2.2. PostgreSQL деректер базасын баптау (pgAdmin арқылы)
1. [PostgreSQL](https://www.postgresql.org/download/) орнатыңыз (орнату кезінде **pgAdmin 4** бірге орнатылады).
2. **pgAdmin 4** бағдарламасын ашып, `postgres` серверіне қосылыңыз.
3. **Databases** бөліміне оң жақ батырмамен басып, **Create → Database...** таңдаңыз.
4. Деректер базасының атауын `edutest_db` деп енгізіп, **Save** басыңыз.
   *(Немесе терминалда `psql -U postgres -c "CREATE DATABASE edutest_db;"` командасын орындаңыз).*

### 2.3. Backend серверін іске қосу (1-терминал)
VS Code ішінде жаңа терминал ашыңыз (**Terminal → New Terminal**) және келесі командаларды ретімен орындаңыз:

```bash
cd backend
python -m venv venv
```

Виртуалды ортаны іске қосу:
- **Windows (PowerShell):**
  ```powershell
  .\venv\Scripts\Activate.ps1
  ```
- **Windows (CMD):**
  ```cmd
  venv\Scripts\activate.bat
  ```
- **macOS / Linux:**
  ```bash
  source venv/bin/activate
  ```

Кітапханаларды орнату және `.env` файлын дайындау:
```bash
pip install -r requirements.txt
cp .env.example .env
```
*(Windows CMD-де `copy .env.example .env` командасын қолданыңыз).*

`backend/.env` файлын ашып, `DATABASE_URL` мәнін өз PostgreSQL құпиясөзіңізге сәйкес тексеріңіз:
```env
DATABASE_URL=postgresql://postgres:СИЗДИН_КУПИЯСОЗ@localhost:5432/edutest_db
```

Миграцияны орындау және Backend серверін қосу:
```bash
alembic upgrade head
uvicorn app.main:app --reload --port 8000
```
Сәтті іске қосылғанда браузерден `http://localhost:8000/docs` мекенжайында Swagger API құжаттамасы ашылады.

### 2.4. Frontend серверін іске қосу (2-терминал)
VS Code-та **тағы бір жаңа терминал** ашыңыз (Backend терминалын жаппаңыз!) және орындаңыз:

```bash
cd frontend
cp .env.example .env
npm install
npm run dev
```
Браузерден **`http://localhost:5173`** мекенжайын ашыңыз.

### 2.5. Демо аккаунт арқылы кіру
Сервер алғаш қосылғанда деректер базасына автоматты түрде демо аккаунт жазылады:
- **Электрондық пошта:** `adilet.kairatuly@edu.kz`
- **Құпиясөз:** `password123`

*(Немесе «Тіркелу» қойындысы арқылы жаңа аккаунт аша аласыз).*

---

## 3. AI API кілтін қосу
`backend/.env` файлында:
- **Gemini API** қолдану үшін ([Google AI Studio](https://aistudio.google.com/) сайтынан кілт алыңыз):
  ```env
  AI_PROVIDER=gemini
  GEMINI_API_KEY=AIzaSy...сіздің_кілтіңіз
  ```
- **OpenAI API** қолдану үшін:
  ```env
  AI_PROVIDER=openai
  OPENAI_API_KEY=sk-...сіздің_кілтіңіз
  ```
- **Demo режимі** (API кілтінсіз материал мәтінінен сұрақ құрастыру):
  ```env
  AI_PROVIDER=demo
  ```

---

## 3.1. Соңғы жаңартулар (аудит нәтижесі)
- **Жаңа тәуелділіктер:** backend — `Pillow` (аватар); frontend — `i18next`, `react-i18next`. Орнату: `pip install -r requirements.txt`, `npm install`.
- **Миграциялар:** `cd backend && alembic upgrade head`. `001`/`002` идемпотентті, сондықтан Docker-дағы `database/schema.sql` бар базада да, бос базада да қатесіз жұмыс істейді. Бар деректер өшпейді.
- **002 миграциясы қосады:** `users.avatar_url`, `users.interface_lang`, `tests.topic`, `questions.source_page/topic/bloom_level/key_terms`, `user_answers.similarity`, қосалқы кесте `generation_jobs` (AI генерациясының нақты прогресі; негізгі 8 кесте құрылымы өзгермеді).
- **Аватарлар:** `backend/app/uploads/avatars` (Docker-да `backend_uploads` volume). JPG/PNG/WEBP, ≤ 2 МБ, 320×320 PNG-ге қайта кодталады.
- **Тіл:** интерфейс қазақша/орысша/ағылшынша (`frontend/src/i18n/locales/*.json`), таңдау `localStorage`-та сақталады. AI генерация тілі интерфейс тілінен тәуелсіз, генератор бетінде бөлек таңдалады.
- **API кілттері** тек `backend/.env` ішінде; кодта кілт жоқ.
- **Тесттер:** `cd backend && pytest tests -q`.

---

## 3.2. Тесттермен бөлісу, экспорт және импорт
- **«Менің тесттерім»** бөлімінде тек өзіңіз құрған (немесе импорттаған) тесттер тұрады. Әр тестте **Бөлісу** және **Экспорт** батырмалары бар, ал беттің жоғарғы жағында **Импорт (.json)** батырмасы.
- **Бөлісу (қолжетімділік беру):** EduTest-те тіркелген пайдаланушының email-ын енгізесіз. Ол тестті **«Тестілеу»** бөлімінде «Бөлісілген» белгісімен көріп, тапсыра алады. Бірақ дұрыс жауаптарды көрмейді, тестті өзгерте, көшіре немесе экспорттай алмайды. Қолжетімділікті кез келген уақытта жабуға болады. Сол терезеде тестті тапсырғандардың нәтижелері (аты, пайыз, уақыт) көрінеді.
- **«Тестілеу»** бөлімінде өз тесттеріңіз бен сізге қолжетімділік берілген тесттер бірге тұрады.
- **Экспорт** батырмасында үш нұсқа бар:
  - **Word (.docx)** — басып шығаруға немесе жіберуге ыңғайлы құжат: тек сұрақтар мен жауап нұсқалары, «Аты-жөні / Тобы / Күні» жолымен;
  - **Word + жауап кілті** — сол құжат, ал соңында дұрыс жауаптар мен түсініктемелер кестесі (мұғалімге);
  - **JSON (импорт үшін)** — тест дұрыс жауаптарымен бірге `.edutest.json` файлына сақталады. Алушы оны **Импорт** арқылы өзіне жаңа тест ретінде қосады және оның иесі болады.
- **API:** `GET /api/tests?scope=own|shared|all`, `GET /api/tests/{id}/export?format=docx|json&answers=true|false`, `POST /api/tests/import`, `GET|POST /api/tests/{id}/shares`, `DELETE /api/tests/{id}/shares/{user_id}`, `GET /api/tests/{id}/participants`.
- **Миграция:** `003_test_shares` жаңа `test_shares` кестесін қосады (`alembic upgrade head`).
- **Тексеру сценарийі:** backend іске қосулы кезде `cd backend/tests && python e2e_sharing.py`.

---

## 4. Docker арқылы бір командамен іске қосу (балама жол)
Егер компьютеріңізде Docker Desktop орнатылған болса:
```bash
cp .env.example .env
docker-compose up --build
```
- Frontend: `http://localhost:5173`
- Backend API: `http://localhost:8000/docs`

---

## 4.1. Render-ге орналастыру (тегін, бір сервис)
Жоба бір Docker сервис ретінде орналасады: `Dockerfile` frontend-ті құрастырады, ал FastAPI оны API-мен бірге бір доменнен береді.
1. **Neon** (https://neon.tech) сайтында жаңа жоба немесе жаңа база ашып, қосылу жолын (`postgresql://...`) көшіріңіз.
2. **Render → New → Blueprint** бөлімінде осы репозиторийді таңдаңыз (`render.yaml` автоматты оқылады).
3. `DATABASE_URL` өрісіне Neon жолын қойып, **Apply** басыңыз.
4. Іске қосылғанда `alembic upgrade head` өзі орындалады. `SECRET_KEY` пен демо аккаунттың құпиясөзі (`SEED_DEMO_PASSWORD`) Render-де автоматты түрде жасалады.
- AI: әдепкіде `AI_PROVIDER=demo`. Gemini немесе OpenAI қосу үшін Render → Environment бөлімінде `AI_PROVIDER` пен `GEMINI_API_KEY`/`OPENAI_API_KEY` мәндерін орнатыңыз.
- Тегін Render дискі тұрақты емес: жүктелген файлдар мен аватарлар қайта іске қосылғанда өшеді. Тест үшін материал мәтіні базада сақталады, сондықтан тесттер, нәтижелер және бөлісулер жоғалмайды.

---

## 5. GitHub-қа жүктеу командалары
```bash
git init
git add .
git commit -m "AI Quiz Generator (EduTest) толық жобасы"
git branch -M main
git remote add origin https://github.com/СИЗДИН_ЛОГИН/EduTest.git
git push -u origin main
```
