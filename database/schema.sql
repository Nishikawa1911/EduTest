-- AI Quiz Generator (EduTest) - PostgreSQL Деректер базасының схемасы (3NF)
-- Құжаттағы 2.5 бөлім (Кесте 2.7, 2.8, 2.9) бойынша 8 негізгі кесте

-- 1. Users (Пайдаланушылар)
CREATE TABLE IF NOT EXISTS users (
    user_id SERIAL PRIMARY KEY,
    full_name VARCHAR(100) NOT NULL,
    email VARCHAR(120) UNIQUE NOT NULL,
    password_hash VARCHAR(255) NOT NULL,
    role VARCHAR(20) NOT NULL DEFAULT 'student', -- student / teacher / admin
    avatar_url VARCHAR(255),
    interface_lang VARCHAR(10) NOT NULL DEFAULT 'kk',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 2. Materials (Оқу материалдары)
CREATE TABLE IF NOT EXISTS materials (
    material_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    file_name VARCHAR(255) NOT NULL,
    file_type VARCHAR(10) NOT NULL, -- PDF, DOCX, PPTX, TXT
    file_size INTEGER NOT NULL,
    storage_path VARCHAR(255) NOT NULL,
    extracted_text TEXT NOT NULL DEFAULT '',
    uploaded_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 3. Tests (Құрастырылған тесттер)
CREATE TABLE IF NOT EXISTS tests (
    test_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    material_id INTEGER REFERENCES materials(material_id) ON DELETE SET NULL,
    title VARCHAR(200) NOT NULL,
    difficulty VARCHAR(10) NOT NULL DEFAULT 'medium', -- easy / medium / hard
    language VARCHAR(5) NOT NULL DEFAULT 'kk',       -- kk / ru / en
    question_count SMALLINT NOT NULL DEFAULT 0,
    time_limit_min SMALLINT NOT NULL DEFAULT 15,
    topic VARCHAR(200) DEFAULT '',                  -- генерация кезінде көрсетілген тақырып
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 4. Questions (Тест сұрақтары)
CREATE TABLE IF NOT EXISTS questions (
    question_id SERIAL PRIMARY KEY,
    test_id INTEGER NOT NULL REFERENCES tests(test_id) ON DELETE CASCADE,
    question_text TEXT NOT NULL,
    question_type VARCHAR(20) NOT NULL DEFAULT 'single', -- single / multiple / true_false / open
    order_no SMALLINT NOT NULL DEFAULT 1,
    points SMALLINT NOT NULL DEFAULT 1,
    source_fragment TEXT DEFAULT '',
    explanation TEXT DEFAULT '',
    source_page VARCHAR(40) DEFAULT '',             -- «3-бет» / «2-слайд»
    topic VARCHAR(200) DEFAULT '',
    bloom_level VARCHAR(20) DEFAULT '',             -- remember / understand / apply / analyze / evaluate
    key_terms TEXT DEFAULT ''
);

-- 5. Answers (Сұрақтардың жауап нұсқалары)
CREATE TABLE IF NOT EXISTS answers (
    answer_id SERIAL PRIMARY KEY,
    question_id INTEGER NOT NULL REFERENCES questions(question_id) ON DELETE CASCADE,
    answer_text TEXT NOT NULL,
    is_correct BOOLEAN NOT NULL DEFAULT FALSE
);

-- 6. TestResults (Тест тапсыру нәтижелері)
CREATE TABLE IF NOT EXISTS test_results (
    result_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    test_id INTEGER NOT NULL REFERENCES tests(test_id) ON DELETE CASCADE,
    score SMALLINT NOT NULL DEFAULT 0,
    max_score SMALLINT NOT NULL DEFAULT 0,
    percent NUMERIC(5, 2) NOT NULL DEFAULT 0.00,
    duration_sec INTEGER NOT NULL DEFAULT 0,
    ai_recommendation TEXT DEFAULT '',
    finished_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 7. UserAnswers (Пайдаланушының әр сұраққа берген жауабы)
CREATE TABLE IF NOT EXISTS user_answers (
    user_answer_id SERIAL PRIMARY KEY,
    result_id INTEGER NOT NULL REFERENCES test_results(result_id) ON DELETE CASCADE,
    question_id INTEGER NOT NULL REFERENCES questions(question_id) ON DELETE CASCADE,
    answer_id INTEGER REFERENCES answers(answer_id) ON DELETE SET NULL,
    open_text TEXT,
    is_correct BOOLEAN NOT NULL DEFAULT FALSE,
    earned_points SMALLINT NOT NULL DEFAULT 0,
    similarity NUMERIC(4,3)                          -- ашық сұрақтың мағыналық сәйкестігі 0–1
);

-- 8. History (Пайдаланушы әрекеттерінің журналы)
CREATE TABLE IF NOT EXISTS history (
    history_id SERIAL PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    action VARCHAR(50) NOT NULL,
    details TEXT DEFAULT '',
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);

-- 9. generation_jobs: AI генерациясының нақты прогресі (қосалқы техникалық кесте; негізгі 8 кестенің құрылымын өзгертпейді)
CREATE TABLE IF NOT EXISTS generation_jobs (
    job_id VARCHAR(36) PRIMARY KEY,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    status VARCHAR(20) NOT NULL DEFAULT 'queued',
    stage SMALLINT NOT NULL DEFAULT 1,
    progress SMALLINT NOT NULL DEFAULT 0,
    test_id INTEGER REFERENCES tests(test_id) ON DELETE SET NULL,
    error_code VARCHAR(50),
    error_message TEXT,
    warning_code VARCHAR(50),
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_generation_jobs_user_id ON generation_jobs(user_id);

-- 10. test_shares: тесттермен бөлісу (иесі басқа пайдаланушыға тапсыруға рұқсат береді)
CREATE TABLE IF NOT EXISTS test_shares (
    share_id SERIAL PRIMARY KEY,
    test_id INTEGER NOT NULL REFERENCES tests(test_id) ON DELETE CASCADE,
    user_id INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    shared_by INTEGER NOT NULL REFERENCES users(user_id) ON DELETE CASCADE,
    created_at TIMESTAMP NOT NULL DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT uq_test_shares_test_user UNIQUE (test_id, user_id)
);
CREATE INDEX IF NOT EXISTS ix_test_shares_test_id ON test_shares(test_id);
CREATE INDEX IF NOT EXISTS ix_test_shares_user_id ON test_shares(user_id);

-- Индекстер (өнімділікті арттыру үшін)
CREATE INDEX IF NOT EXISTS idx_materials_user_id ON materials(user_id);
CREATE INDEX IF NOT EXISTS idx_tests_user_id ON tests(user_id);
CREATE INDEX IF NOT EXISTS idx_questions_test_id ON questions(test_id);
CREATE INDEX IF NOT EXISTS idx_answers_question_id ON answers(question_id);
CREATE INDEX IF NOT EXISTS idx_test_results_user_id ON test_results(user_id);
CREATE INDEX IF NOT EXISTS idx_user_answers_result_id ON user_answers(result_id);
CREATE INDEX IF NOT EXISTS idx_history_user_id ON history(user_id);
