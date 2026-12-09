-- Бастапқы демонстрациялық деректер (Құжаттағы прототиптерге сәйкес)
-- Ескерту: Демо аккаунт құпиясөзі: password123 (bcrypt хэш түрінде сақталады)
-- Автоматты seed_data.py арқылы да іске қосылады.

INSERT INTO users (full_name, email, password_hash, role, interface_lang)
VALUES (
    'Әділет Қайратұлы',
    'adilet.kairatuly@edu.kz',
    '$2b$12$LQv3c1yqBWVHxkd0LHAkCOYz6TtxMQJqhN8/X4.G0h1J7f4hK2P4u',
    'student',
    'kk'
)
ON CONFLICT (email) DO NOTHING;
