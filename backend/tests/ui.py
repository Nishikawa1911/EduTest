import random, re
from playwright.sync_api import sync_playwright
U="http://localhost:5173"; sfx=random.randint(10000,99999); email=f"ui{sfx}@test.kz"
res=[]
def chk(n,c): res.append((n,bool(c))); print(("PASS" if c else "FAIL"),n)
with sync_playwright() as p:
    b=p.chromium.launch()
    ctx=b.new_context(viewport={"width":1280,"height":800}); pg=ctx.new_page()
    pg.goto(U+"/auth"); pg.wait_for_timeout(800)
    # language switching on auth page + persistence
    pg.get_by_role("button",name="РУС").first.click(); pg.wait_for_timeout(300)
    body=pg.inner_text("body"); chk("auth RU applied", re.search("Войти|Вход|Регистрация",body))
    pg.reload(); pg.wait_for_timeout(800)
    chk("RU persists on reload", re.search("Войти|Вход|Регистрация",pg.inner_text("body")))
    pg.get_by_role("button",name="ENG").first.click(); pg.wait_for_timeout(300)
    chk("EN applied", re.search("Sign in|Log in|Register",pg.inner_text("body")))
    pg.get_by_role("button",name="ҚАЗ").first.click(); pg.wait_for_timeout(300)
    # register
    pg.get_by_text(re.compile("Тіркелу|Register",re.I)).first.click(); pg.wait_for_timeout(200)
    pg.locator('input[type=text]').first.fill("UI Test"); pg.locator('input[type=email]').fill(email); pg.locator('input[type=password]').fill("Passw0rd!")
    pg.locator('button[type=submit]').click(); pg.wait_for_url(re.compile(r"/$|/dashboard"),timeout=8000); pg.wait_for_timeout(800)
    chk("registered, dashboard", "/auth" not in pg.url)
    # switch to EN then logout, fresh context login -> profile language applied
    pg.get_by_role("button",name="ENG").first.click(); pg.wait_for_timeout(800)
    tok=pg.evaluate("localStorage.getItem('edutest_lang')||localStorage.getItem('i18nextLng')"); chk("lang stored in localStorage", tok=="en")
    ctx2=b.new_context(viewport={"width":1280,"height":800}); p2=ctx2.new_page(); p2.goto(U+"/auth"); p2.wait_for_timeout(800)
    p2.locator('input[type=email]').fill(email); p2.locator('input[type=password]').fill("Passw0rd!"); p2.locator('button[type=submit]').click()
    p2.wait_for_timeout(2500)
    chk("fresh browser login applies profile lang (EN)", p2.evaluate("localStorage.getItem('i18nextLng')||localStorage.getItem('edutest_lang')")=="en" and re.search("Dashboard|Materials|Settings",p2.inner_text("body")))
    # avatar upload in settings
    p2.goto(U+"/settings"); p2.wait_for_timeout(800)
    p2.set_input_files('input[type=file]',"/home/claude/edu/tests/avatar.png"); p2.wait_for_timeout(1500)
    chk("avatar img shown", p2.locator("img[src*='/uploads/avatars/']").count()>0)
    p2.reload(); p2.wait_for_timeout(1200)
    chk("avatar persists after reload", p2.locator("img[src*='/uploads/avatars/']").count()>0)
    # upload material + generate
    p2.goto(U+"/materials"); p2.wait_for_timeout(600)
    p2.set_input_files('input[type=file]',"/home/claude/edu/tests/sample_kk.pdf"); p2.wait_for_timeout(2500)
    chk("material listed", "sample_kk" in p2.inner_text("body"))
    p2.goto(U+"/generator"); p2.wait_for_timeout(1000); p2.screenshot(path="shots/ui_gen.png")
    print(p2.inner_text("body")[:600])
    b.close()
print(sum(1 for _,c in res if c),"/",len(res))
