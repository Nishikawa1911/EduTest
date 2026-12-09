"""Бөлісу / экспорт / импорт сценарийі (іске қосулы backend-ке қарсы: python tests/e2e_sharing.py)."""
import json
import os
import random
import httpx

B = os.environ.get("EDUTEST_API", "http://localhost:8000")
c = httpx.Client(base_url=B, timeout=60)
sfx = random.randint(10000, 99999)


def H(tok, lang="kk"):
    return {"Authorization": f"Bearer {tok}", "Accept-Language": lang}


def reg(n):
    r = c.post("/api/auth/register", json={"full_name": f"User {n}", "email": f"s{n}{sfx}@test.kz", "password": "Passw0rd!"})
    assert r.status_code == 201, r.text
    return r.json()


A, Bu, Cu = reg("a"), reg("b"), reg("c")
ta, tb, tc = A["access_token"], Bu["access_token"], Cu["access_token"]

# 1. Импорт (A) — экспорт файлынсыз, қолмен жазылған JSON
src = {
    "format": "edutest.test", "version": 1,
    "test": {
        "title": "Информатика негіздері", "difficulty": "easy", "language": "kk", "time_limit_min": 10,
        "questions": [
            {"question_text": "1 байт неше бит?", "question_type": "single", "points": 1,
             "answers": [{"answer_text": "8", "is_correct": True}, {"answer_text": "16", "is_correct": False}]},
            {"question_text": "Python — бағдарламалау тілі", "question_type": "true_false", "points": 1,
             "answers": [{"answer_text": "Ақиқат", "is_correct": True}, {"answer_text": "Жалған", "is_correct": False}]},
        ],
    },
}
r = c.post("/api/tests/import", files={"file": ("t.json", json.dumps(src, ensure_ascii=False).encode(), "application/json")}, headers=H(ta))
assert r.status_code == 201, r.text
tid = r.json()["test_id"]
assert r.json()["question_count"] == 2

# Жарамсыз импорт
r = c.post("/api/tests/import", files={"file": ("bad.json", b"{not json", "application/json")}, headers=H(ta, "ru"))
assert r.status_code == 422 and r.json()["detail"]["code"] == "import_invalid_file", r.text
bad = json.loads(json.dumps(src)); bad["test"]["questions"][0]["answers"][0]["is_correct"] = False
r = c.post("/api/tests/import", files={"file": ("b.json", json.dumps(bad).encode(), "application/json")}, headers=H(ta))
assert r.status_code == 422 and r.json()["detail"]["code"] == "question_need_correct", r.text

# 2. Экспорт → B импорттайды (файл арқылы жіберу)
r = c.get(f"/api/tests/{tid}/export", headers=H(ta))  # әдепкі: Word
assert r.status_code == 200 and r.content[:2] == b"PK" and "wordprocessingml" in r.headers["content-type"], r.headers
import io, docx
text = "\n".join(p.text for p in docx.Document(io.BytesIO(r.content)).paragraphs)
assert "1 байт неше бит?" in text and "А) 8" in text
r = c.get(f"/api/tests/{tid}/export?answers=true", headers=H(ta, "ru"))
d = docx.Document(io.BytesIO(r.content))
assert d.tables and d.tables[0].rows[1].cells[1].text == "А) 8", [c.text for c in d.tables[0].rows[1].cells]
r = c.get(f"/api/tests/{tid}/export?format=json", headers=H(ta))
assert r.status_code == 200 and "attachment" in r.headers["content-disposition"], r.headers
exported = r.content
assert json.loads(exported)["test"]["questions"][0]["answers"][0]["is_correct"] is True
assert c.get(f"/api/tests/{tid}/export?format=json", headers=H(tb)).status_code == 404  # бөтен адам экспорттай алмайды
r = c.post("/api/tests/import", files={"file": ("x.edutest.json", exported, "application/json")}, headers=H(tb))
assert r.status_code == 201, r.text
b_copy = r.json()["test_id"]
assert [t["test_id"] for t in c.get("/api/tests", headers=H(tb)).json()] == [b_copy]

# 3. Бөлісуге дейін C тестті көрмейді
assert c.get(f"/api/testing/{tid}", headers=H(tc)).status_code == 404

# 4. A → C бөліседі
assert c.post(f"/api/tests/{tid}/shares", json={"email": "nobody@x.kz"}, headers=H(ta)).json()["detail"]["code"] == "share_user_not_found"
assert c.post(f"/api/tests/{tid}/shares", json={"email": A["user"]["email"]}, headers=H(ta)).json()["detail"]["code"] == "share_self"
r = c.post(f"/api/tests/{tid}/shares", json={"email": Cu["user"]["email"].upper()}, headers=H(ta))
assert r.status_code == 201, r.text
assert c.post(f"/api/tests/{tid}/shares", json={"email": Cu["user"]["email"]}, headers=H(ta)).status_code == 409
assert c.post(f"/api/tests/{tid}/shares", json={"email": A["user"]["email"]}, headers=H(tb)).status_code == 404  # иесі емес
assert len(c.get(f"/api/tests/{tid}/shares", headers=H(ta)).json()) == 1

# 5. C үшін: «Менің тесттерім» бос, «Тестілеу» тізімінде A-ның тесті бар
assert c.get("/api/tests", headers=H(tc)).json() == []
shared = c.get("/api/tests?scope=shared", headers=H(tc)).json()
assert [t["test_id"] for t in shared] == [tid] and shared[0]["is_owner"] is False and shared[0]["owner_name"] == "User a"
assert [t["test_id"] for t in c.get("/api/tests?scope=all", headers=H(tc)).json()] == [tid]
own = c.get("/api/tests", headers=H(ta)).json()
assert own[0]["share_count"] == 1 and own[0]["is_owner"] is True

# 6. C тестті тапсырады, бірақ дұрыс жауаптарды/редакторды/экспортты көрмейді
for path in (f"/api/tests/{tid}", f"/api/tests/{tid}/export", f"/api/tests/{tid}/shares", f"/api/tests/{tid}/participants"):
    assert c.get(path, headers=H(tc)).status_code == 404, path
assert c.put(f"/api/tests/{tid}", json={"title": "hack"}, headers=H(tc)).status_code == 404
assert c.post(f"/api/tests/{tid}/duplicate", headers=H(tc)).status_code == 404
assert c.delete(f"/api/tests/{tid}", headers=H(tc)).status_code == 404
tt = c.get(f"/api/testing/{tid}", headers=H(tc)).json()
assert "is_correct" not in json.dumps(tt)
answers = [{"question_id": q["question_id"], "selected_answer_ids": [q["answers"][0]["answer_id"]]} for q in tt["questions"]]
res = c.post(f"/api/testing/{tid}/submit", json={"duration_sec": 40, "answers": answers}, headers=H(tc))
assert res.status_code == 200, res.text
rid = res.json()["result_id"]
assert res.json()["percent"] == 100.0
assert c.get(f"/api/results/{rid}", headers=H(tc)).status_code == 200

# 7. A қатысушылардың нәтижесін көреді
parts = c.get(f"/api/tests/{tid}/participants", headers=H(ta)).json()
assert len(parts) == 1 and parts[0]["email"] == Cu["user"]["email"] and parts[0]["percent"] == 100.0

# 8. Қолжетімділікті жабу: C тапсыра алмайды, бірақ өз нәтижесі сақталады
assert c.delete(f"/api/tests/{tid}/shares/{Cu['user']['user_id']}", headers=H(ta)).status_code == 204
assert c.get(f"/api/testing/{tid}", headers=H(tc)).status_code == 404
assert c.get(f"/api/results/{rid}", headers=H(tc)).status_code == 200

# 9. Алушы өзін шығара алады; бөтен share-ді өшіре алмайды
c.post(f"/api/tests/{tid}/shares", json={"email": Cu["user"]["email"]}, headers=H(ta))
c.post(f"/api/tests/{tid}/shares", json={"email": Bu["user"]["email"]}, headers=H(ta))
assert c.delete(f"/api/tests/{tid}/shares/{Bu['user']['user_id']}", headers=H(tc)).status_code == 404
assert c.delete(f"/api/tests/{tid}/shares/{Cu['user']['user_id']}", headers=H(tc)).status_code == 204
assert c.get("/api/tests?scope=shared", headers=H(tc)).json() == []

# 10. Тест өшірілсе — бөлісулер де өшеді
assert c.delete(f"/api/tests/{tid}", headers=H(ta)).status_code == 204
assert c.get("/api/tests?scope=shared", headers=H(tb)).json() == []

print("OK: sharing / export / import сценарийі өтті")
