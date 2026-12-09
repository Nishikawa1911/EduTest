import httpx, time, json, sys, os
B="http://localhost:8000"
def H(tok,lang="kk"): return {"Authorization":f"Bearer {tok}","Accept-Language":lang}
c=httpx.Client(base_url=B,timeout=60)
import random; sfx=random.randint(1000,9999)
def reg(n):
    r=c.post("/api/auth/register",json={"full_name":f"User {n}","email":f"u{n}{sfx}@test.kz","password":"Passw0rd!"},headers={"Accept-Language":"ru"}); assert r.status_code==201,r.text
    return r.json()
A=reg("a"); Bu=reg("b"); ta=A["access_token"]; tb=Bu["access_token"]
print("lang from register header:",A["user"]["interface_lang"])
# upload
r=c.post("/api/materials/upload",files={"file":("sample_kk.pdf",open("sample_kk.pdf","rb"),"application/pdf")},headers=H(ta)); print("upload",r.status_code); m=r.json(); mid=m["material_id"]
# bad uploads
r=c.post("/api/materials/upload",files={"file":("evil.pdf",b"MZ not a pdf at all"*10,"application/pdf")},headers=H(ta,"en")); print("fake pdf:",r.status_code,r.json()["detail"]["message"])
r=c.post("/api/materials/upload",files={"file":("a.exe",b"x"*100,"application/octet-stream")},headers=H(ta,"ru")); print("exe:",r.status_code,r.json()["detail"]["message"])
r=c.post("/api/materials/upload",files={"file":("big.txt",b"a"*(26*1024*1024),"text/plain")},headers=H(ta,"kk")); print("26MB:",r.status_code,r.json()["detail"]["message"])
# topics
r=c.get(f"/api/ai-generator/topics/{mid}",headers=H(ta)); print("topics",r.json())
# topic not found
for lg in ("kk","ru","en"):
    r=c.post("/api/ai-generator/generate",json={"material_id":mid,"topic":"Фотосинтез","question_count":10,"difficulty":"medium","language":"kk","question_types":["single"]},headers=H(ta,lg)); print("notfound",lg,r.status_code,r.json()["detail"])
# generate
def gen(lang,topic="",types=("single","multiple","true_false","open"),cnt=10,diff="medium",tok=None,glang=None):
    r=c.post("/api/ai-generator/generate",json={"material_id":mid,"topic":topic,"question_count":cnt,"difficulty":diff,"language":glang or lang,"question_types":list(types)},headers=H(tok or ta,lang)); assert r.status_code==202,r.text
    jid=r.json()["job_id"]; seen=[]
    for _ in range(60):
        j=c.get(f"/api/ai-generator/jobs/{jid}",headers=H(tok or ta,lang)).json(); seen.append((j["stage"],j["progress"]))
        if j["status"] in("done","failed"): break
        time.sleep(0.3)
    return j,seen
j,seen=gen("kk"); print("job",j["status"],j["test_id"],j["warnings"],seen[:6])
tid=j["test_id"]
t=c.get(f"/api/tests/{tid}",headers=H(ta)).json(); print("questions",len(t["questions"]),[q["question_type"] for q in t["questions"]])
print({k:t["questions"][0][k] for k in ("source_page","topic","bloom_level","key_terms","source_fragment")})
# language independence: UI en, generation ru
j2,_=gen("en",topic="Нейрондық желі",glang="ru",cnt=5,types=("single","true_false")); print("ru gen under en UI",j2["status"],j2["warnings"]); t2=c.get(f"/api/tests/{j2['test_id']}",headers=H(ta,"en")).json(); print(t2["language"],t2["questions"][0]["question_text"][:80])
# isolation
print("B sees A test:",c.get(f"/api/tests/{tid}",headers=H(tb)).status_code, "B materials:",c.get("/api/materials",headers=H(tb)).json(), "B take:",c.get(f"/api/testing/{tid}",headers=H(tb)).status_code, "B job:",c.get(f"/api/ai-generator/jobs/{j['job_id']}",headers=H(tb)).status_code)
# avatar
from PIL import Image; import io
im=Image.new("RGB",(500,300),(200,40,40)); buf=io.BytesIO(); im.save(buf,"PNG")
r=c.post("/api/profile/avatar",files={"file":("me.png",buf.getvalue(),"image/png")},headers=H(ta)); print("avatar",r.status_code,r.json()["avatar_url"]); url=r.json()["avatar_url"]
print("avatar served",c.get(url).status_code, c.get(url).headers["content-type"])
r=c.post("/api/profile/avatar",files={"file":("me.gif",b"GIF89a",  "image/gif")},headers=H(ta,"ru")); print("gif",r.status_code,r.json()["detail"]["message"])
r=c.post("/api/profile/avatar",files={"file":("me.png",b"notanimage"*50,"image/png")},headers=H(ta,"en")); print("fake png",r.status_code,r.json()["detail"]["message"])
r=c.post("/api/profile/avatar",files={"file":("me.jpg",b"a"*(3*1024*1024),"image/jpeg")},headers=H(ta,"en")); print("3MB",r.status_code,r.json()["detail"]["message"])
print("B profile avatar:",c.get("/api/profile",headers=H(tb)).json()["user"]["avatar_url"])
# take test
tt=c.get(f"/api/testing/{tid}",headers=H(ta)).json()
full=c.get(f"/api/tests/{tid}",headers=H(ta)).json()
ans=[]
for q,fq in zip(tt["questions"],full["questions"]):
    if q["question_type"]=="open": ans.append({"question_id":q["question_id"],"open_text":fq["answers"][0]["answer_text"][:200]})
    else: ans.append({"question_id":q["question_id"],"selected_answer_ids":[a["answer_id"] for a in fq["answers"] if a["is_correct"]]})
ans[0]["selected_answer_ids"]=[a["answer_id"] for a in full["questions"][0]["answers"] if not a["is_correct"]][:1]
res=c.post(f"/api/testing/{tid}/submit",json={"duration_sec":95,"answers":ans},headers=H(ta,"ru")).json(); print("result",res["percent"],res["correct_count"],res["wrong_count"],res["ai_recommendation"],res["weak_topics"],res["topic_stats"][:2])
rid=res["result_id"]
for lg in ("kk","en"): print(lg,c.get(f"/api/results/{rid}",headers=H(ta,lg)).json()["ai_recommendation"])
pdf=c.get(f"/api/reports/{rid}/pdf",headers=H(ta,"en")); print("pdf",pdf.status_code,pdf.headers["content-type"],len(pdf.content)); open("report_en.pdf","wb").write(pdf.content)
print("B result access:",c.get(f"/api/results/{rid}",headers=H(tb)).status_code)
# history
print([ (h["action"],h["details"][:40]) for h in c.get("/api/history",headers=H(ta)).json()][:5])
# editor roundtrip keeps results
full["questions"][1]["question_text"]+=" (өңделді)"
r=c.put(f"/api/tests/{tid}",json={"title":full["title"],"questions":full["questions"]},headers=H(ta)); print("edit",r.status_code)
print("result still intact:",c.get(f"/api/results/{rid}",headers=H(ta)).json()["percent"])
bad=json_q=full["questions"][:]; bad[0]=dict(bad[0]); bad[0]["answers"]=[dict(a,is_correct=False) for a in bad[0]["answers"]]
r=c.put(f"/api/tests/{tid}",json={"questions":bad},headers=H(ta,"en")); print("invalid edit",r.status_code,r.json()["detail"]["message"])
# regenerate one
r=c.post(f"/api/ai-generator/tests/{tid}/regenerate-question",json={"question_type":"single","avoid_texts":[q["question_text"] for q in full["questions"]]},headers=H(ta)); print("regen",r.status_code,r.json().get("question_text","")[:80])
# persistence after re-login
r=c.post("/api/auth/login",json={"email":A["user"]["email"],"password":"Passw0rd!"},headers=H(ta)); tk=r.json()["access_token"]
print("after relogin: tests",len(c.get("/api/tests",headers=H(tk)).json()),"materials",len(c.get("/api/materials",headers=H(tk)).json()),"avatar",r.json()["user"]["avatar_url"])
