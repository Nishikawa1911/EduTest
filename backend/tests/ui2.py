import random,re
from playwright.sync_api import sync_playwright
U="http://localhost:5173"; email=f"ui2{random.randint(10000,99999)}@test.kz"
with sync_playwright() as p:
    b=p.chromium.launch(); pg=b.new_page(viewport={"width":1280,"height":900})
    pg.goto(U+"/auth"); pg.get_by_text(re.compile("Тіркелу")).first.click()
    pg.locator('input[type=text]').first.fill("U2"); pg.locator('input[type=email]').fill(email); pg.locator('input[type=password]').fill("Passw0rd!"); pg.locator('button[type=submit]').click(); pg.wait_for_timeout(1500)
    pg.goto(U+"/materials"); pg.wait_for_timeout(500); pg.set_input_files('input[type=file]',"sample_kk.pdf"); pg.wait_for_timeout(2500)
    pg.goto(U+"/generator"); pg.wait_for_timeout(800)
    pg.locator("select").first.select_option(index=1); pg.wait_for_timeout(1200)
    # wrong topic message
    inp=pg.locator("input[type=text]").last; inp.fill("Фотосинтез")
    pg.get_by_role("button",name=re.compile("Генерация|Құрастыру|Тест құру|Generate",re.I)).last.click(); pg.wait_for_timeout(2000)
    print("MSG:", "Таңдалған тақырып жүктелген материалдан табылмады" in pg.inner_text("body"))
    inp.fill("")
    pg.get_by_role("button",name=re.compile("Генерация|Құрастыру|Тест құру|Generate",re.I)).last.click()
    pg.wait_for_url(re.compile("edit"),timeout=40000); pg.wait_for_timeout(1000)
    t=pg.inner_text("body"); print("EDITOR:", "Бет" in t or "бет" in t, len(re.findall("Көзі|Source|Дереккөз",t)))
    pg.screenshot(path="shots/ui_editor.png",full_page=True)
    pg.goto(U+"/my-tests"); pg.wait_for_timeout(800)
    pg.get_by_role("button",name=re.compile("Тапсыру|Take",re.I)).first.click(); pg.wait_for_timeout(1500)
    print("URL",pg.url)
    pg.reload(); pg.wait_for_timeout(1000)
    for i in range(15):
        if pg.locator("textarea").count(): pg.locator("textarea").first.fill("деректерден заңдылықтарды үйренетін алгоритмдер")
        else: pg.locator("button:has(span:has-text(')'))").first.click()
        pg.wait_for_timeout(200)
        if i<14: pg.get_by_role("button",name=re.compile("Келесі")).click(); pg.wait_for_timeout(200)
    # autosave: reload keeps answers
    pg.reload(); pg.wait_for_timeout(1200); print("DRAFT restored:", "Сұрақ" in pg.inner_text("body"))
    pg.get_by_role("button",name=re.compile("Тестті аяқтау")).click(); pg.wait_for_timeout(1500)
    for nm in ("Иә","Аяқтау","Растау"):
        b2=pg.get_by_role("button",name=re.compile(nm))
        if pg.url.endswith("testing/10") and b2.count() and b2.last.is_visible(): b2.last.click(); pg.wait_for_timeout(1500)
    pg.wait_for_timeout(1500); print("URL",pg.url); pg.screenshot(path="shots/ui_result.png",full_page=True)
    print("RESULT:", bool(re.search(r"\d+(\.\d+)?%",pg.inner_text("body"))))
    with pg.expect_download(timeout=15000) as d: pg.get_by_role("button",name=re.compile("PDF",re.I)).first.click()
    print("PDF:", d.value.suggested_filename)
    b.close()
