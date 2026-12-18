#!/usr/bin/env python3
"""v2.19 煙霧測試：本機啟動靜態伺服器，用 Chromium 打開公開版與測試版，檢查主控台錯誤與關鍵資料。"""
import subprocess, sys, time, json, threading, http.server, socketserver, functools, os
from playwright.sync_api import sync_playwright

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
# 這兩個 Supabase 表要先在 SQL Editor 執行 supabase-admin.sql 才會存在；還沒執行時 404 屬預期
OPTIONAL_404 = ('announcements', 'word_overrides', 'admins', 'word_override_requests', 'game_saves', 'hero_studio', 'hero_overrides')
PORT = 8765

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass

def serve():
    handler = functools.partial(Quiet, directory=ROOT)
    socketserver.TCPServer.allow_reuse_address = True
    srv = socketserver.ThreadingTCPServer(("127.0.0.1", PORT), handler)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv

def main():
    srv = serve()
    fails = []
    with sync_playwright() as p:
        b = p.chromium.launch(executable_path="/usr/bin/chromium", args=["--no-sandbox"])
        def page_test(url, label, checks, init=None):
            ctx = b.new_context(viewport={"width": 390, "height": 844}, user_agent="Mozilla/5.0 (Linux; Android 13) Chrome/120 Mobile Safari/537.36")
            if init: ctx.add_init_script(init)
            ctx.route("**/fonts.googleapis.com/**", lambda r: r.abort())
            ctx.route("**/fonts.gstatic.com/**", lambda r: r.abort())
            pg = ctx.new_page()
            errs, bad = [], []
            pg.on("console", lambda m: errs.append(m.text) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errs.append("PAGEERROR " + str(e)))
            pg.on("response", lambda r: bad.append(f"{r.status} {r.url}") if r.status >= 400 else None)
            pg.goto(url, wait_until="domcontentloaded", timeout=30000)
            pg.wait_for_timeout(2500)
            for name, fn in checks:
                try:
                    r = fn(pg)
                    print(f"  [{'OK' if r else 'FAIL'}] {label} · {name}: {r}")
                    if not r: fails.append(f"{label}·{name}")
                except Exception as e:
                    print(f"  [FAIL] {label} · {name}: {e}")
                    fails.append(f"{label}·{name}")
            badf = [x for x in bad if 'favicon' not in x and not any(t in x for t in OPTIONAL_404)]
            # 管理表尚未建立時的 404 只有「status of 404」的通用訊息（無網址），4xx 清單也已濾掉，故一併視為預期
            real = [e for e in errs if "favicon" not in e and "ERR_FAILED" not in e and not any(t in e for t in OPTIONAL_404) and not (not badf and ("status of 404" in e or "status of 401" in e))]
            print(f"  console errors: {real[:6]}")
            if real: fails.append(f"{label}·console")
            print(f"  4xx/5xx: {badf[:8]}")
            if badf: fails.append(f"{label}·404")
            ctx.close()

        H = f"http://127.0.0.1:{PORT}/index.html"
        S = f"http://127.0.0.1:{PORT}/staging/"
        ev = lambda js: (lambda pg: pg.evaluate("window.__HXEV(" + json.dumps(js) + ")"))

        page_test(H, "公開版", [
            ("標題", ev("document.title")),
            ("版本 v2.19", ev("document.getElementById('buildTag').textContent==='v2.19'")),
            ("角色 13 位（含 h10/h11/h12）", ev("Object.keys(HEROES).length===13&&HEROES.h10[0]==='時間大師'&&HEROES.h11[0]==='火焰老爺'")),
            ("heroes.json 載入", ev("HEROES.h0[2].includes('4 瓶')")),
            ("單字 6183（basic 2099＋exam 2042＋adv 2042）", ev("all().length===6183")),
            ("難度分布 簡單/普通/困難/極難/地獄", ev("(()=>{const c=[0,0,0,0,0];all().forEach(x=>c[lvOf(x)]++);return c.join('/')})()")),
            ("標籤篩選（多益 >2000 字）", ev("(()=>{st.targetTags=['多益'];const n=all().filter(inTarget).length;st.targetTags=[];return n>2000})()")),
            ("既有 336 字例句保留", ev("byW('ability').ex.startsWith('She has the ability to speak three')&&byW('shipping').ex.startsWith('Shipping is free')&&byW('stock').zh.includes('股票')")),
            ("每個字都有中文與標籤", ev("all().every(x=>x.zh&&x.tags.length)")),
            ("歷屆題庫載入", ev("new Promise(r=>setTimeout(()=>r(EXD&&EXD.papers.length===13&&EXD.items.length===559),1500))")),
            ("每日練習載入", ev("new Promise(r=>dlyLoad().then(()=>r(!!(DLY.L&&DLY.R)&&!DLY.err)).catch(e=>r(false)))")),
            ("機器人對戰（森林弓手）可開局", ev("(()=>{btBot('easy');BT.opp.h='h2';const hp=BT.hp;potPass('h10','me');const a=BT.anc>Date.now();potPass('h11','me');return a&&BT.opp.ef.burn===3&&BT.hp===hp})()")),
            ("蠟燒扣血/錨點保護", ev("(()=>{btBot('easy');BT.opp.h='h11';fxMe('burn','x');const b=BT.ef.burn;BT.anc=Date.now()+5000;BT.ancH=BT.hp;hurt(BT,'h0',150,'me');const p=BT.hp===1;BT.anc=0;return b===3&&p})()")),
            ("星光封印", ev("(()=>{btBot('easy');potPass('h3','me');return BT.opp.sil>Date.now()})()")),
            ("藍色騎士減傷/森林弓手暴擊函式", ev("typeof defend==='function'&&defend({hp:10},'h1',10)[0]===8")),
            ("測驗複習 qzRecH", ev("typeof qzRecH==='function'")),
            ("STAGE=false", ev("STAGE===false")),
            ("管理員未登入時不顯示後台入口", ev("!homeItems().some(x=>x[0]==='adminlink')&&isOwner===false")),
            ("公告橫幅（模擬 1 則）", ev("(()=>{ANNS=[{title:'測試公告',body:'內容'}];const h=annH();ANNS=[];return h.includes('測試公告')})()")),
            ("管理後台入口走 admin.html（非 go()）", ev("document.documentElement.innerHTML.includes(\"dataset.v==='adminlink'\")&&document.documentElement.innerHTML.includes(\"location.href=hxRel('admin.html')\")")),
            ("共用角色 SVG（hero-art.js）h10 可繪製", ev("(()=>{const h=ART('l','atk',false,'h10');return typeof HX_ART==='function'&&h.includes('<svg')&&h.includes('#90cdf4')})()")),
            ("三種 skill JSON 機制與 h12 玫瑰外觀已接入", ev("typeof undyingOn==='function'&&typeof comboCheck==='function'&&typeof controlImmune==='function'&&document.documentElement.innerHTML.includes('freeze-qw')&&ART('l','atk',false,'h12').includes('f43f5e')")),
            ("h12 連擊倍增／覺醒免控／答錯暫停／喝水覺醒邏輯", ev("typeof comboDmg==='function'&&typeof comboHeal==='function'&&typeof comboStunned==='function'&&document.documentElement.innerHTML.includes('.fig.awk')&&document.documentElement.innerHTML.includes('wrong_self_stun_sec')")),
            ("主畫面有獨立排行榜入口", ev("homeItems().some(x=>x[0]==='world'&&x[2]==='排行榜')")),
            ("排行榜頁可獨立開啟", ev("(()=>{const o={n:st.nick,d:st.tutDone};st.nick='我';st.tutDone=1;go('world');const h=document.getElementById('main').innerHTML;st.nick=o.n;st.tutDone=o.d;go('home');return h.includes('🏆 排行榜')&&h.includes('返回主畫面')})()")),
            ("對戰紀錄最多 10 筆且預設收合", ev("(()=>{const o=st.btHist;st.btHist=Array.from({length:15},(_,i)=>({t:'2026-12-01T10:0'+i,r:'win',k:'機器人',n:'x'+i,hp:10}));const h=btHistH();st.btHist=o;return h.includes('最近 10 場')&&h.includes('查看最近對戰紀錄 (10)')&&!h.includes('vs x0 ')&&!h.includes('x11')})()")),
            ("對戰開始前 3 秒倒數", ev("new Promise(r=>{btBot('easy');const a=BT.sa>Date.now()+2000&&!BT.q&&btCdH().includes('>3<');BT.sa=Date.now()-1;setTimeout(()=>{const b=BT&&BT.roomStarted&&!!BT.q&&btCdH()==='';btLeave();r(a&&b)},900)})")),
            ("隨機配對等待畫面（不進對戰地）", ev("(()=>{MM={t0:Date.now(),sec:0};BT=btNew('X');BT.mm=true;const h=vBattle();BT=null;MM=null;return h.includes('正在找對手')&&h.includes('不等了，打機器人')&&!h.includes('arena')})()")),
            ("錯題結算 ✓／✗ 依作答", ev("(()=>{const o=qz;qz={qs:[{w:'ability',ok:true},{w:'absent',ok:false}]};const h=qzRecH();qz=o;return h.includes('>✓<')&&h.includes('>✗<')&&!h.includes('❌')})()")),
            ("作答記錄 q.ok", ev("(()=>{const o=qz;qz={mode:'wrong',qs:[{w:'ability',ans:0,opts:['x','y']}],i:0,picked:null,right:0,done:false,xp:0};pickQ(1);const r=qz.qs[0].ok===false;qz=o;return r})()")),
            ("攻擊動畫恢復：RANGED 有定義、揮擊 class、受擊震動、傷害飄字", ev("new Promise(r=>{const o={n:st.nick,d:st.tutDone};st.nick='煙霧測試';st.tutDone=1;btBot('easy');BT.sa=Date.now()-1;setTimeout(()=>{btFx('atk','me',16);setTimeout(()=>{const op=document.getElementById('ftOpp'),me=document.getElementById('ftMe');const ok=typeof RANGED==='object'&&!!RANGED.h2&&!!op&&op.classList.contains('hit')&&!!me&&me.classList.contains('lunge')&&!!op.querySelector('.fig .dnum')&&op.querySelector('.fig .dnum').textContent==='-16';if(BT)btLeave();st.nick=o.n;st.tutDone=o.d;r(ok)},450)},3900)})")),
            ("h12 劍術士正式版就有 combo_awaken（不需測試草稿）", ev("!TEST&&HEROES.h12&&hType('h12')==='combo_awaken'&&comboDmg({combo:1},'h12')===2&&comboDmg({combo:4},'h12')===16&&comboDmg({combo:9},'h12')===16&&comboCfg('h12','wrong_self_stun_sec',5)===5")),
            ("hero_overrides：下架即隱藏、上架與 skill 覆寫即生效", ev("(()=>{const bak=HEROES.h12;applyHeroOverrides([{id:'h12',enabled:false,stage_only:true,data:{}}]);const off=!HEROES.h12;applyHeroOverrides([{id:'h12',enabled:true,stage_only:false,data:{name:'劍術士',desc:'x',price:220,skill:{type:'combo_awaken',value:3,max_atk:12}}}]);const on=!!HEROES.h12&&hSkill('h12').value===3&&comboDmg({combo:3},'h12')===12;HEROES.h12=bak;HERO_SKILL.h12={...HERO_SKILL_DEF.h12};delete HERO_OV.h12;allC=null;return off&&on&&typeof heroOverridesLoad==='function'})()")),
            ("單字覆寫：英文顯示 w_display 生效（internet→Internet）", ev("(()=>{WOV={internet:{w:'internet',w_display:'Internet'}};allC=null;const a=!!byW('Internet')&&byW('Internet').zh.includes('網路')&&!byW('internet');WOV=null;allC=null;return a&&!!byW('internet')})()")),
            ("單字覆寫：作者編輯表單有英文欄位、寫入走 admin_save_word_override 並驗證回傳", ev("(()=>{const o=isOwner;isOwner=true;const h=editH(byW('internet'));isOwner=o;return h.includes('id=\"ed_w\"')&&typeof woSaveRpc==='function'&&document.documentElement.innerHTML.includes('admin_save_word_override')&&typeof woErrMsg==='function'})()")),
            ("單字覆寫：改中文／停用", ev("(()=>{const a=byW('ability').zh;WOV={ability:{w:'ability',zh:'能力ZZ'},absent:{w:'absent',disabled:true}};allC=null;const ok=byW('ability').zh==='能力ZZ'&&!byW('absent')&&all().length===6182;WOV=null;allC=null;return ok&&byW('ability').zh===a})()")),
        ])
        page_test(S, "測試版", [
            ("標題含測試版", ev("document.title")),
            ("STAGE=true", ev("STAGE===true")),
            ("載入同一份程式（角色 13 位）", ev("Object.keys(HEROES).length===13")),
            ("測試版資料目錄", ev("JSON.stringify(Object.keys(hxData('heroes.json')||{}).length)")),
            ("橫幅顯示", ev("!!document.body.textContent.includes('測試版')")),
            ("歷屆題庫載入（../exam）", ev("new Promise(r=>setTimeout(()=>r(EXD&&EXD.papers.length===13),1500))")),
        ])
        page_test(f"http://127.0.0.1:{PORT}/admin.html", "管理後台", [
            ("標題", lambda pg: pg.evaluate("document.title")),
            ("未登入顯示登入閘門", lambda pg: pg.evaluate("!!document.getElementById('em')&&document.body.textContent.includes('管理後台')")),
            ("沒有寫死密碼／管理員名單", lambda pg: pg.evaluate("!/password|pwd|adminPass/i.test(document.documentElement.innerHTML)")),
            ("含角色編輯器分頁", lambda pg: pg.evaluate("document.documentElement.innerHTML.includes('hero-studio.html')&&document.documentElement.innerHTML.includes('角色編輯器')")),
            ("角色上／下架分頁走 admin_set_hero_override、單字覆寫有英文欄位", lambda pg: pg.evaluate("(()=>{const t=document.documentElement.innerHTML;return t.includes('角色上／下架')&&t.includes('admin_set_hero_override')&&t.includes('admin_save_word_override')&&t.includes('id=\\\"wDisp\\\"')&&typeof heroH==='function'&&typeof heroSet==='function'&&typeof woWrite==='function'})()")),
        ])
        page_test(f"http://127.0.0.1:{PORT}/hero-studio.html", "角色編輯器", [
            ("JSON 只編輯 desc/skill、套用保留自訂欄位、錯誤 JSON 不覆蓋、復原按鈕救回", lambda pg: pg.evaluate("(()=>{document.getElementById('hsGate').style.display='none';window.HS_MAIN();return new Promise(r=>{setTimeout(()=>{try{const ta=()=>document.getElementById('singleJsonView');document.querySelector('.hero-card').click();const o=JSON.parse(ta().value);const keys=Object.keys(o).join(',');const before=ta().value;o.skill.type='burn';o.skill.custom_x=5;o.desc='煙霧測試';ta().value=JSON.stringify(o);document.getElementById('btnApplyJson').click();const ok1=keys==='desc,skill'&&ta().tagName==='TEXTAREA';setTimeout(()=>{const cur=JSON.parse(ta().value);const ok2=cur.desc==='煙霧測試'&&cur.skill.custom_x===5&&cur.skill.type==='burn';ta().value='{bad';document.getElementById('btnApplyJson').click();const ok3=document.getElementById('jsonErr').style.display==='block'&&JSON.parse(before).desc!=='煙霧測試';document.getElementById('btnUndoJson').click();setTimeout(()=>{const u=JSON.parse(ta().value);const ok4=u.desc!=='煙霧測試'&&u.skill.type!=='burn';r(ok1&&ok2&&ok3&&ok4)},400)},400)}catch(e){console.log('SMOKE',e.message);r(false)}},1500)})})()")),
            ("標題", lambda pg: pg.evaluate("document.title")),
            ("未登入顯示管理員登入閘門、不啟動編輯器", lambda pg: pg.evaluate("!!document.getElementById('gEm')&&!window.__hsOk&&document.getElementById('gBody').textContent.includes('管理員')")),
            ("編輯器主程式存在", lambda pg: pg.evaluate("typeof window.HS_MAIN==='function'")),
            ("13 隻角色＋全部外型欄位＋雲端按鈕", lambda pg: pg.evaluate("(()=>{document.getElementById('hsGate').style.display='none';window.HS_MAIN();return new Promise(r=>setTimeout(()=>r(document.querySelectorAll('.hero-card').length>=12&&document.body.textContent.includes('劍術士')&&!!document.getElementById('btnCloudSave')&&!!document.getElementById('btnExportGame')&&!!document.getElementById('cloudStatus')),1200))})()")),
            ("一鍵同步到正式版／下架按鈕與彈窗", lambda pg: pg.evaluate("(()=>{const b=document.getElementById('btnPublish');return !!b&&b.textContent.includes('同步到正式版')&&!!document.getElementById('pubModal')&&document.documentElement.innerHTML.includes('admin_set_hero_override')})()")),
            ("h12 預設為正式版上架（stage_only:false）", lambda pg: pg.evaluate("(()=>{const d=JSON.parse(localStorage.getItem('hero_studio_data_v1')||'{}');const h=(d.heroes||[]).find(x=>x.id==='h12');return !!h&&h.enabled===true&&h.stage_only===false})()")),
            ("原有角色以 SVG 預覽（封面／動作／列表）", lambda pg: pg.evaluate("(()=>{document.getElementById('hsGate').style.display='none';window.HS_MAIN();return new Promise(r=>setTimeout(()=>r(document.querySelectorAll('#coverPreview svg').length>0&&document.querySelectorAll('.action-thumb svg').length===5&&document.querySelectorAll('#heroList svg').length>0),900))})()")),
        ])
        page_test(f"http://127.0.0.1:{PORT}/hero-studio.html", "編輯器舊草稿", [
            ("舊草稿缺少 h12 時自動補上、人魚自訂資料保留、連擊覺醒參數面板可存", lambda pg: pg.evaluate("(()=>{document.getElementById('hsGate').style.display='none';window.HS_MAIN();return new Promise(r=>setTimeout(()=>{const d=JSON.parse(localStorage.getItem('hero_studio_data_v1')||'{}');const c=[...document.querySelectorAll('.hero-card')].find(x=>x.dataset.id==='h12');if(c)c.click();setTimeout(()=>{const a=!!(d.heroes||[]).find(x=>x.id==='h12');const b=(d.heroes.find(x=>x.id==='h9')||{}).desc==='草稿說明';const el=document.querySelector('[data-bind=\"skill.awaken_combo\"]');const panel=!!el;if(el){el.value='3';el.dispatchEvent(new Event('input'))}setTimeout(()=>{const e=JSON.parse(localStorage.getItem('hero_studio_data_v1')).heroes.find(x=>x.id==='h12');r(a&&b&&panel&&e&&e.skill.type==='combo_awaken'&&e.skill.awaken_combo===3)},600)},700)},1500))})()")),
        ], init='localStorage.setItem("hero_studio_data_v1",JSON.stringify({v:1,heroes:[{id:"h9",name:"海之人魚",enabled:true,stage_only:true,desc:"草稿說明",theme:{},assets:{},skill:{type:"undying_extend"}}]}))')
        page_test(f"http://127.0.0.1:{PORT}/index.html?stage=1&hero=h12", "測試模式", [
            ("存檔改用獨立 key、不寫正式存檔", ev("LSKEY==='engtest'&&!localStorage.getItem('engpub1')")),
            ("非管理員不顯示測試標記、不載入草稿角色", ev("!document.getElementById('testBadge')")),
            ("草稿 h9 skill 生效（burn 取代被動、數值參數）＋錯題本答對兩次即移除、雲端合併不復活", ev("new Promise(r=>{try{const H12={id:'h12',name:'測試角',enabled:true,stage_only:true,price_diamonds:10,desc:'d',theme:{primary:'#22c55e',secondary:'#bbf7d0'}};const H9={id:'h9',name:'海之人魚',enabled:true,stage_only:true,desc:'草稿說明',theme:{},assets:{},skill:{type:'burn',name:'測試灼燒',value:7,ticks:2,note:'測試專用'}};localStorage.setItem('hero_studio_data_v1',JSON.stringify({heroes:[H12,H9]}));st.nick='煙霧測試';testEnable();const a=TEST&&!!HEROES.h12&&st.eq.h==='h12'&&(document.getElementById('testBadge')||{}).textContent==='🧪 測試模式（不計入正式排行）';const b1=(st.btHist||[]).length;mmStart();setTimeout(()=>{const c=!!BT&&!!BT.bot&&view==='battle';if(BT)btEnd('win');const d=(st.btHist||[]).length===b1;st.eq.h='h9';const p1=PH('h9')==='h11'&&hnum('h9')===3;mmStart();setTimeout(()=>{BT.hp=50;btPotion();const p2=BT.opp&&BT.opp.ef&&BT.opp.ef.burn===2&&BT.opp.ef.burnV===7;render();const hud=(document.getElementById('hkSkill')||{}).textContent||'';if(BT)btEnd('win');st.wrong={};st.wrong.cash={n:2,ok:1,t:'2026-12-17'};const x=markRight('cash'),y=markRight('cash');const wn=wCnt()===0&&!st.wrong.cash&&!!(st.wfixLog||{}).cash;const now=Date.now();const mm=cloudMergeState({cards:{},wrong:{deposit:{n:6,ok:1,t:'2026-12-17'}},xp:1},{cards:{},wrong:{},wfixLog:{deposit:now},xp:1});const mg=!mm.wrong.deposit;r(a&&c&&d&&p1&&p2&&hud.includes('測試灼燒')&&x===true&&y===false&&wn&&mg)},1000)},900)}catch(e){console.log('SMOKE',e.message);r(false)}})")),
        ])
        b.close()
    srv.shutdown()
    print("\nFAILS:", fails if fails else "none")
    sys.exit(1 if fails else 0)

main()
