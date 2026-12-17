#!/usr/bin/env python3
"""v2.7 patch: merge staging heroes/skills + qzRecH + matchmaking fix + staging env + data/*.json loader.
Each replacement asserts exact match count so the patch never silently misses."""
import re, sys
P='/home/ubuntu/hero-english/index.html'
h=open(P,encoding='utf-8').read()
log=[]
def rep(old,new,n=1,label=''):
    global h
    c=h.count(old)
    if c!=n:
        print(f'FAIL [{label}] expected {n} got {c}: {old[:120]!r}'); sys.exit(1)
    h=h.replace(old,new)
    log.append(label)

# ---------------- 0. version ----------------
rep('<span id="buildTag" title="頁面版本">v2.6</span>','<span id="buildTag" title="頁面版本">v2.7</span>',1,'version')

# ---------------- 1. data loader (before WORDS_RAW) ----------------
loader = r"""/* ---------- v2.7 資料檔載入：data/*.json 為準，index.html 內建的只是備援（沒有 JSON 時使用） ---------- */
const STAGE=/測試版/.test(document.title),__DATAREL=(STAGE?'../':'');
function hxJson(p){try{const x=new XMLHttpRequest();x.open('GET',p,false);x.send(null);if(x.status!==200)return null;return JSON.parse(x.responseText)}catch(e){return null}}
function hxData(f){return hxJson(__DATAREL+(STAGE?'data/staging/':'data/')+f)||(STAGE?hxJson(__DATAREL+'data/'+f):null)}
const hxRel=p=>__DATAREL+p;
const WORDS_RAW=(()=>{const x=hxData('words.json');
  if(x&&Array.isArray(x.words)&&x.words.length)return x.words.map(r=>[r.w,r.pos||'',r.zh||'',r.ex||'',r.exz||''].join('|')).join('\n');
  return `"""
rep('const WORDS_RAW=`', loader, 1, 'WORDS_RAW loader head')
rep("值得去。`;\nconst DIFF_BASE=", "值得去。`})();\nconst DIFF_BASE=", 1, 'WORDS_RAW loader tail')
# STAGE was re-declared later -> remove duplicate
rep("const STAGE=/測試版/.test(document.title),EXAM='2027-04-24'", "const EXAM='2027-04-24'", 1, 'STAGE dedupe')

# ---------------- 2. HEROES ----------------
m=re.search(r"const HEROES=\{.*?\n h9:\[[^\n]*\]\};", h, re.S)
assert m, 'HEROES block'
heroes_new = r"""const HEROES_DEF={
 h0:['橘色勇者',0,'最初的夥伴，拿著長劍。被動：每瓶回血藥水補 20 點，藥水有 4 瓶（其他角色 3 瓶）',{c1:'#e8590c',c2:'#ffb84d',hair:'#3b2314',cape:'#c2410c',em:'#ffd84d'}],
 h1:['藍色騎士',40,'戴著銀色頭盔，防禦很穩。被動：總血量 120，受到的攻擊傷害減少 20%',{c1:'#2b5fd9',c2:'#8fb3ff',hair:'#1d2340',cape:'#1e3a8a',em:'#9be7ff',acc:'helm'}],
 h2:['森林弓手',60,'綠色斗篷，在森林裡長大。被動：每次攻擊有 20% 機率暴擊（傷害 ×1.5）；喝藥水時釋放技能，下一次攻擊傷害 ×1.5',{c1:'#2f855a',c2:'#9ae6b4',hair:'#7b4a1e',cape:'#22543d',em:'#f6e05e',acc:'hood'}],
 h3:['星光魔法師',80,'尖帽子上有星星，會背咒語。被動：喝藥水時解除身上所有負面效果（冰凍、櫻花遮眼、地獄題），並封印對手 5 秒：這 5 秒內對手不能喝藥水、不能放技能',{c1:'#6b46c1',c2:'#d6bcfa',hair:'#f1e9ff',cape:'#44337a',em:'#fbd38d',acc:'wizard'}],
 h4:['貓耳忍者',100,'安靜又快，丟手裡劍遠程攻擊。被動：15% 機率閃避攻擊；喝藥水後 3 回合內，免疫下一次傷害',{c1:'#2d3748',c2:'#718096',hair:'#1a202c',cape:'#c53030',em:'#fc8181',acc:'cat'}],
 h5:['櫻花少女 愛子',120,'日本女高中生，撒出櫻花花瓣遠程攻擊。被動：喝藥水時排除這題兩個錯誤選項，並用櫻花遮住對手的單字 3 秒',{c1:'#1e2a5a',c2:'#f7fafc',hair:'#2a1a12',cape:'#1e2a5a',em:'#e53e3e',acc:'school',long:1,skirt:1,nocape:1}],
 h6:['冰雪公主',150,'冰晶法杖射出雪花遠程攻擊。被動：喝藥水時冰凍對手，對手下一題答了也不算',{c1:'#3182ce',c2:'#bee3f8',hair:'#e2e8f0',cape:'#90cdf4',em:'#ffffff',acc:'tiara',long:1,sk:['#fff0e6','#f3d1bd']}],
 h7:['單字機器人',150,'鐵做的身體，記憶體超大。被動：喝藥水時讓對手下一題的單字和選項全部變成地獄難度，自己這一題換成簡單的單字',{bot:1}],
 h8:['黃金國王',200,'拿黃金權杖。被動「斬殺」：對手血量低於 10% 直接擊倒。技能「復活」：回血藥水換成復活按鈕，按下後 10 秒內倒下，會用 20 點血復活，並且無敵 3 秒（免疫所有傷害）',{c1:'#b7791f',c2:'#faf089',hair:'#744210',cape:'#9b2c2c',em:'#fefcbf',acc:'crown'}],
 h9:['海之人魚',180,'在海裡長大，拿三叉戟近身噴水花。被動：血量歸 0 時免死 5 秒，這 5 秒傷害翻倍，每答對一題回 5 點血（5 秒後血量高於 1 就活下來）',{c1:'#0f9b8e',c2:'#81e6d9',hair:'#d53f8c',cape:'#0b7285',em:'#ffd6e8',acc:'shell',long:1,tail:1,nocape:1}],
 h10:['時間大師',200,'白色長髮，拿時鐘法杖的魔法師。被動「時間錨點」：喝回血藥水時，把血量鎖在那個位置 5 秒；這 5 秒內照樣會被扣血（但不會倒下），5 秒後血量回到鎖定的位置',{c1:'#1e3a8a',c2:'#90cdf4',hair:'#eef1f7',cape:'#1a2a6c',em:'#f6c453',acc:'clock',long:1}],
 h11:['火焰老爺',220,'白鬍子的火焰老魔法師，手上燒著火球。被動「灼燒」：喝回血藥水時點燃對手，對手接下來 3 次答題，每次被燒 −5 血（星光魔法師喝藥水可以解除）',{c1:'#9b2c2c',c2:'#f6ad55',hair:'#f2f2f2',cape:'#742a2a',em:'#ffb703',acc:'flame'}]};
/* data/heroes.json 覆蓋內建角色（名稱、價格、說明、外觀）；JSON 內新出現的 id 會排在最後 */
const HEROES=(()=>{const x=hxData('heroes.json');if(!x||typeof x!=='object')return HEROES_DEF;const o={};
  for(const k of [...Object.keys(HEROES_DEF),...Object.keys(x).filter(k=>!HEROES_DEF[k]).sort()]){const d=HEROES_DEF[k],v=x[k];if(!v){if(d)o[k]=d;continue}
    if(typeof v.name!=='string'||!v.name){if(d)o[k]=d;continue}
    o[k]=[String(v.name).slice(0,12),Math.max(0,Number(v.price)||0),String(v.desc||(d?d[2]:'')),{...(d?d[3]:{}),...(v.style&&typeof v.style==='object'?v.style:{})}]}
  return o})();"""
h=h[:m.start()]+heroes_new+h[m.end():]
log.append('HEROES')

# ---------------- 3. shop override after BGBOT ----------------
shop = r"""/* data/shop.json 覆蓋商店價格與說明（背景、外框、稱號、頭像） */
(()=>{const s=hxData('shop.json');if(!s)return;try{
  for(const [k,v] of Object.entries(s.bgs||{}))if(BGS[k]){if(v.name)BGS[k][0]=String(v.name);if(v.price!=null)BGS[k][1]=Math.max(0,Number(v.price)||0);if(v.desc)BGS[k][2]=String(v.desc)}
  for(const [k,v] of Object.entries(s.frames||{}))if(FR[k]){if(v.name)FR[k][0]=String(v.name);if(v.price!=null)FR[k][1]=Math.max(0,Number(v.price)||0)}
  for(const [k,v] of Object.entries(s.titles||{}))if(TT[k]){if(v.name)TT[k][0]=String(v.name);if(v.price!=null)TT[k][1]=Math.max(0,Number(v.price)||0)}
  for(const [k,v] of Object.entries(s.avatars||{}))if(AVBUY[k]){if(v.name)AVBUY[k][0]=String(v.name);if(v.price!=null)AVBUY[k][1]=Math.max(0,Number(v.price)||0);if(v.desc!=null)AVBUY[k][2]=String(v.desc)}
  if(s.heroPrice!=null)VPRICE=Math.max(0,Number(s.heroPrice)||0)}catch(e){}})();
"""
rep('const VPRICE=30;','let VPRICE=30;',1,'VPRICE let')
rep('/* ---------- boot ---------- */',shop+'/* ---------- boot ---------- */',1,'shop insert')
log.append('shop')

# ---------------- 4. relative paths for exam/daily ----------------
rep("async function exLoad(){/* 此 repo 未含 exam/data.json；避免每次啟動都請求必定 404 的缺檔。取得可信原始題庫後再恢復載入。 */EXD=null;EXP={};EXI={};exErr='目前部署未附歷屆試題資料，請先使用內建快問快答。'}",
    "async function exLoad(){try{const r=await fetch(hxRel('exam/data.json'));if(!r.ok)throw new Error(r.status);EXD=await r.json();EXP={};EXI={};for(const p of EXD.pas)EXP[p.id]=p;for(const it of EXD.items)EXI[it.id]=it;exTok=null;exCnt={};exErr='';if(['exam','wrong','learn','list','quiz'].includes(view)&&!exS)render()}catch(e){EXD=null;exErr='歷屆試題載入失敗，請重新整理一次。'}}",1,'exam load')
rep("fetch('daily/listen.json')","fetch(hxRel('daily/listen.json'))",1,'daily path1')
rep("fetch('daily/read.json')","fetch(hxRel('daily/read.json'))",1,'daily path2')

# ---------------- 5. quiz review (qzRecH) ----------------
qzrec = r"""function qzRecH(){const L=qz.qs.map(q=>({q,y:byW(q.w)})).filter(o=>o.y);if(!L.length)return '';
  return `<div class="exrec" style="margin-top:10px;text-align:left"><b>剛才答過的 ${L.length} 題</b> <span class="note">中文或難度不對，可以按「✏️ 修改」</span><div class="list">${L.map(({q,y})=>`<div class="it"><div class="row" style="justify-content:space-between;align-items:center"><span>${q.ok?'✅':'❌'} <b style="font-size:19px">${esc(y.w)}</b> <span class="note">${esc(y.pos)}</span> ${esc(y.zh)} <span class="note">${LV[lvOf(y)]}${st.wrong[y.w]?'':'・已克服'}</span></span><button type="button" data-edw="${esc(y.w)}">${editW===y.w?'取消':'✏️ 修改'}</button></div>${editW===y.w?editH(y):''}</div>`).join('')}</div></div>`}
function vQuizEnd(){"""
rep("function vQuizEnd(){", qzrec, 1, 'qzRecH')
rep("""<button type="button" id="qx">回錯題本</button></div></div>`;
  const stars=""","""<button type="button" id="qx">回錯題本</button></div></div>${qzRecH()}`;
  const stars=""",1,'qzRecH call')
# editW / exrec style check

# ---------------- 6. battle constants & hero passives ----------------
rep("BLOW=30,BLS=5000;","BLOW=30,BLS=5000,BANC=5000,BURN=5;",1,'consts')
rep("const hmx=h=>h==='h1'?120:BMAX,","const hnum=h=>h==='h0'?4:BHN,hmx=h=>h==='h1'?120:BMAX,",1,'hnum')
rep("function atkMul(A,h){let m=1;if(h==='h2'&&A.arcP>0){m*=1.5;A.arcP=0}if(A.ls>Date.now())m*=2;return m}",
    "function atkMul(A,h){let m=1;if(h==='h2'&&A.arcP>0){m*=1.5;A.arcP=0}if(h==='h2'&&Math.random()<.2){m*=1.5;BT.log.unshift('🏹 暴擊！傷害 ×1.5')}if(A.ls>Date.now())m*=2;return m}",1,'atkMul')
rep("if(Math.random()<.15)return [0,'🥷 閃避！']}return [d,'']}","if(Math.random()<.15)return [0,'🥷 閃避！']}return [h==='h1'?Math.round(d*.8):d,'']}",1,'defend')
rep("function hurt(D,h,d,who){if(D.ls>Date.now()||D.inv>Date.now())return 0;D.hp=Math.max(0,D.hp-d);",
    "function hurt(D,h,d,who){if(D.ls>Date.now()||D.inv>Date.now())return 0;if(D.anc>Date.now()){D.hp=Math.max(1,D.hp-d);return d}D.hp=Math.max(0,D.hp-d);",1,'hurt anc')
rep("if(k==='frz')E.frz=1}else{","if(k==='frz')E.frz=1;if(k==='burn')E.burn=3;if(k==='sil')BT.opp.sil=Date.now()+5000}else{",1,'fxTo')
rep("冰凍了你：下一題答了也不算`)}","冰凍了你：下一題答了也不算`)}if(k==='burn'){E.burn=3;BT.log.unshift(`🔥 ${from} 點燃了你：接下來 3 次答題各 −5`)}if(k==='sil'){BT.sil=Date.now()+5000;BT.log.unshift(`🔮 ${from} 封印了你 5 秒：不能喝藥水、不能放技能`)}",1,'fxMe')
rep("  if(h==='h4')S.nimm=3;\n  if(h==='h3'){if(me){const had=BT.ef.hell||BT.ef.frz||BT.ef.cov>Date.now()",
    "  if(h==='h4')S.nimm=3;\n  if(h==='h3'){if(me){fxTo('sil');BT.log.unshift('🔮 封印對手 5 秒：他不能喝藥水、不能放技能')}else fxMe('sil',nm)}\n  if(h==='h7'){if(me){BT.easyN=1;if(BT.q&&BT.picked==null)btNextQ()}else{BT.opp.ef=BT.opp.ef||{};BT.opp.ef.easy=1}}\n  if(h==='h11'){if(me){fxTo('burn');BT.log.unshift('🔥 點燃對手：他接下來 3 次答題各 −5')}else fxMe('burn',nm)}\n  if(h==='h10'){S.ancH=S.hp;S.anc=Date.now()+BANC;BT.log.unshift(me?`⏳ 時間錨點：血量鎖在 ${S.hp}，${BANC/1000} 秒後回到這裡`:`⏳ ${nm} 鎖定了時間錨點（${BANC/1000} 秒）`)}\n  if(h==='h3'){if(me){const had=BT.ef.hell||BT.ef.frz||BT.ef.burn>0||BT.ef.cov>Date.now()",1,'potPass')

# ---------------- 7. bot: hnum / seal / easy / burn ----------------
rep("  if(E.cov>now)return;\n  if(o.nimm>0)o.nimm--;","  if(E.cov>now)return;let drank=0;\n  if(o.nimm>0)o.nimm--;",1,'botAct drank')
rep("if(o.hp<=30&&!(o.rv>now)&&(o.heals||0)<BHN&&","if(o.hp<=30&&!(o.rv>now)&&!(o.sil>now)&&(o.heals||0)<hnum(oh)&&",1,'bot king')
rep("o.hp<=40&&(o.heals||0)<BHN&&now-(o.pcd||0)>BCD&&Math.random()<.55){const h=Math.min(hheal(oh),hmx(oh)-o.hp);o.hp+=h;o.heals=(o.heals||0)+1;o.pcd=now;BT.log.unshift(`${o.n} 喝了回血藥水 +${h}`);btFx('heal','opp');potPass(oh,'opp')}",
    "o.hp<=40&&!(o.sil>now)&&(o.heals||0)<hnum(oh)&&now-(o.pcd||0)>BCD&&Math.random()<.55){const h=Math.min(hheal(oh),hmx(oh)-o.hp);o.hp+=h;o.heals=(o.heals||0)+1;o.pcd=now;BT.log.unshift(`${o.n} 喝了回血藥水 +${h}`);btFx('heal','opp');potPass(oh,'opp');drank=1}",1,'bot drink')
rep("const acc=E.hell?.4:E.elim?.95:BOTACC;E.hell=0;E.elim=0;","const acc=E.hell?.4:E.elim||E.easy?.95:BOTACC;E.hell=0;E.elim=0;E.easy=0;",1,'bot acc')
rep("    else{o.combo=0;hurt(o,oh,BMISS,'opp');BT.log.unshift(`😵 ${o.n} 答錯，自己 −${BMISS}`)}}\n  o.mode=",
    "    else{o.combo=0;hurt(o,oh,BMISS,'opp');BT.log.unshift(`😵 ${o.n} 答錯，自己 −${BMISS}`)}}\n  const E2=o.ef||{};if(!drank&&E2.burn>0&&o.hp>0&&BT.hp>0){E2.burn--;if(oh==='h4'&&o.nimm>0){o.nimm=0;BT.log.unshift(`🥷 ${o.n} 用忍術擋下了灼燒`)}else if(hurt(o,oh,BURN,'opp'))BT.log.unshift(`🔥 ${o.n} 被灼燒 −${BURN}（還剩 ${E2.burn} 次）`)}\n  o.mode=",1,'bot burn')

# ---------------- 8. btNew: client id ----------------
rep("function btNew(code){return {code,r:null,","function btNew(code){return {code,cid:CID,resend:0,pollT:null,r:null,",1,'btNew')
rep("const battleChannelName=id=>","/* 每個分頁（裝置）一個隨機 id：同一帳號在兩台裝置測試時，也認得出「不是我發的」訊息 */\nconst CID=(()=>{let c='';try{c=sessionStorage.getItem('hxcid')||'';if(!c){c=Math.random().toString(36).slice(2,10);sessionStorage.setItem('hxcid',c)}}catch(e){c=Math.random().toString(36).slice(2,10)}return c})();\nconst battleChannelName=id=>",1,'CID')

# ---------------- 9. btSend: cid + resend ----------------
rep("fx:game.fxo||[],over:game.over};const payload={v:1,role:game.role,state}","fx:game.fxo||[],over:game.over,rs:game.resend||0};const payload={v:1,role:game.role,cid:game.cid,state}",1,'btSend payload')
rep("if(signature===game.sent)return;game.sent=signature;","if(signature===game.sent&&!game.force)return;game.force=0;game.sent=signature;",1,'btSend sig')

# ---------------- 10. receive handler: peer by cid ----------------
rep("const d=msg.payload||msg,stt=d.state;if(!stt||d.role===game.role)return;game.peerRole=d.role;btPeers([{...stt,peerUid:d.role,you:false}])",
    "const d=msg.payload||msg,stt=d.state;if(!stt)return;if(d.cid){if(d.cid===game.cid)return}else if(d.role===game.role)return;game.peerRole=d.role;game.peerCid=d.cid||d.role;btPeers([{...stt,peerUid:d.cid||d.role,you:false}])",1,'recv handler')

# ---------------- 11. fx kinds ----------------
rep("['hell','cov','frz'].includes(k)&&!BT.over","['hell','cov','frz','burn','sil'].includes(k)&&!BT.over",1,'fx kinds')

# ---------------- 12. easy question for h7 self ----------------
rep("if(h.length){src=h;hell=true}}\n  if(game.role==='guest'",
    "if(h.length){src=h;hell=true}}\n  if(game.easyN){game.easyN=0;const e=words.filter(x=>lvOf(x)===0);if(e.length>=4){src=e;hell=false}}\n  if(game.role==='guest'",1,'easyN')

# ---------------- 13. burn on my answers ----------------
rep("  if(!ok)markWrong&&markWrong(BT.q.w);\n","  if(!ok)markWrong&&markWrong(BT.q.w);\n  if(BT.ef.burn>0&&BT.hp>0&&!(BT.bot&&o.hp<=0)){BT.ef.burn--;if(mh==='h4'&&BT.nimm>0){BT.nimm=0;BT.log.unshift('🥷 忍術擋下了灼燒')}else if(hurt(BT,mh,BURN,'me'))BT.log.unshift(`🔥 灼燒 −${BURN}（還剩 ${BT.ef.burn} 次）`)}\n",1,'my burn')

# ---------------- 14. timer: time anchor restore ----------------
rep("if(now>=BT.ef.cov)BT.ef.cov=0;r=true}\n  if(r&&view==='battle')render()},500);",
    "if(now>=BT.ef.cov)BT.ef.cov=0;r=true}\n  for(const [S,me] of [[BT,1],[BT.bot?o:null,0]]){if(S&&S.anc){if(now>=S.anc){S.anc=0;if(!BT.over&&S.hp<S.ancH){S.hp=S.ancH;BT.log.unshift(me?`⏳ 時間回溯！血量回到 ${S.ancH}`:`⏳ ${o.n} 時間回溯，血量回到 ${S.ancH}`);BT.log=BT.log.slice(0,6);btFx('heal',me?'me':'opp');if(me)btSend()}}r=true}}\n  if(r&&view==='battle')render()},500);",1,'anc timer')

# ---------------- 15. status bar ----------------
rep("if(BT.opp&&BT.opp.ls>n)c.push(`🧜‍♀️ 對手免死 ${Math.ceil((BT.opp.ls-n)/1000)} 秒`);return c.length?",
    "if(BT.opp&&BT.opp.ls>n)c.push(`🧜‍♀️ 對手免死 ${Math.ceil((BT.opp.ls-n)/1000)} 秒`);if(BT.sil>n)c.push(`🔮 被封印 ${Math.ceil((BT.sil-n)/1000)} 秒`);if(BT.bot&&BT.opp&&BT.opp.sil>n)c.push('🔮 對手被封印');if(BT.anc>n)c.push(`⏳ 錨點 ${Math.ceil((BT.anc-n)/1000)} 秒・會回到 ${BT.ancH} 血`);if(BT.bot&&BT.opp&&BT.opp.anc>n)c.push('⏳ 對手時間錨點中');if(BT.ef.burn>0)c.push(`🔥 你被灼燒：還剩 ${BT.ef.burn} 次`);if(BT.bot&&BT.opp&&BT.opp.ef&&BT.opp.ef.burn>0)c.push(`🔥 對手灼燒中：還剩 ${BT.opp.ef.burn} 次`);return c.length?",1,'btStH')

# ---------------- 16. potion count + seal ----------------
rep("function btPotH(){if(!BT||BT.over||!BT.opp)return '';const n=BHN-(BT.heals||0),","function btPotH(){if(!BT||BT.over||!BT.opp)return '';const n=hnum(myH())-(BT.heals||0),",1,'btPotH n')
rep("${n<=0||cd>0||BT.hp>=hmx(mh)?' disabled':''}","${n<=0||cd>0||BT.hp>=hmx(mh)||BT.sil>Date.now()?' disabled':''}",1,'btPotH sil')
rep("function btPotion(){if(!BT||BT.over||!BT.opp)return;const n=BHN-(BT.heals||0),mh=myH(),mx=hmx(mh);",
    "function btPotion(){if(!BT||BT.over||!BT.opp)return;if(BT.sil>Date.now()){toast('🔮 被封印中，'+Math.ceil((BT.sil-Date.now())/1000)+' 秒內不能喝藥水');return}const n=hnum(myH())-(BT.heals||0),mh=myH(),mx=hmx(mh);",1,'btPotion')
rep("（還剩 ${BHN-BT.heals} 瓶）","（還剩 ${hnum(mh)-BT.heals} 瓶）",1,'btPotion log')

# ---------------- 17. art: clock/flame ----------------
rep("""<circle cx="76" cy="20" r="2" fill="#3182ce"/>`;
  return ''};""","""<circle cx="76" cy="20" r="2" fill="#3182ce"/>`;
  if(a==='clock')return `<path d="M44 74l16 8 16-8-3-6-13 6-13-6z" fill="${e}"/><path d="M37 27q23-12 46 0" stroke="${e}" stroke-width="3" fill="none"/><circle cx="60" cy="18" r="7" fill="#fff8e1" stroke="${e}" stroke-width="2.5"/><path d="M60 18v-4.5M60 18l3.5 2" stroke="#1a2a6c" stroke-width="1.6" stroke-linecap="round"/>`;
  if(a==='flame')return `<path d="M26 32L70 0L94 32z" fill="${c}"/><ellipse cx="60" cy="32" rx="38" ry="6" fill="${P.c1}"/><path d="M70 1q9 6 3 13q-3-5-6-2q-2-6 3-11z" fill="#ff7b00"/><path d="M42 42q7-5 13 0M65 42q6-5 13 0" stroke="#fff" stroke-width="4" stroke-linecap="round" fill="none"/><path d="M37 57q4 36 23 46q19-10 23-46q-9 7-23 7t-23-7z" fill="#f7f7f7" stroke="#cfd4da" stroke-width="1.5"/><path d="M45 60q8-6 15 0q7-6 15 0q-7 5-15 1q-8 4-15-1z" fill="#e2e6ea"/>`;
  return ''};""",1,'HACC')
rep("hk==='h8'?WSCEP:`<g transform=\"rotate(-18 96 92)\">","hk==='h8'?WSCEP:hk==='h10'?WCLK(P):hk==='h11'?WFIRE:`<g transform=\"rotate(-18 96 92)\">",1,'weapon chain')
wclk = open('/tmp/hx/zip_lines_2072_2073.txt',encoding='utf-8').read() if False else None
rep("let battleAudio=null;function battleSound(kind){",
 """const WCLK=P=>`<circle cx="96" cy="30" r="19" fill="#90cdf4" opacity=".25"/><g transform="rotate(-10 96 92)"><rect x="93" y="42" width="6" height="64" rx="3" fill="#2c3e8f" stroke="${P.em}" stroke-width="1.2"/><circle cx="96" cy="28" r="13" fill="none" stroke="${P.em}" stroke-width="3"/><circle cx="96" cy="28" r="8" fill="#fff8e1" stroke="${P.em}" stroke-width="1.5"/><path d="M96 28v-6M96 28l4 3" stroke="#1a2a6c" stroke-width="1.8" stroke-linecap="round"/><path d="M96 13v-5M96 43v5M81 28h-5M111 28h5" stroke="${P.em}" stroke-width="2"/></g>`;
const WFIRE=`<path d="M95 106l-1-62q-3-6 0-12" stroke="#6b3e1f" stroke-width="6" fill="none" stroke-linecap="round"/><circle cx="94" cy="28" r="17" fill="#ff7b00" opacity=".25"/><path d="M94 12q12 10 8 20q-2 8-8 8t-8-8q-2-8 4-12q0 6 4 6q-4-8 0-14z" fill="#ff7b00"/><path d="M94 24q6 5 3 11q-1 3-3 3t-3-3q-1-5 3-11z" fill="#ffd166"/>`;
let battleAudio=null;function battleSound(kind){""",1,'WCLK/WFIRE')

# ---------------- 18. cloud init in staging (login ok, writes stay off) ----------------
rep("async function cloudInit(){if(cloudStarted||STAGE)return;","async function cloudInit(){if(cloudStarted)return;",1,'cloudInit')

# ---------------- 19. matchmaking: env + poll + STAGE prefix ----------------
rep("const {data:rows,error}=await cloudClient.rpc('battle_room_enter',{p_room_code:options.matchmaking?null:code,p_matchmaking:!!options.matchmaking});if(error||!Array.isArray(rows)||!rows[0]){",
    "if(STAGE&&!options.matchmaking&&!code.startsWith('STG'))code='STG'+code.slice(0,5);let {data:rows,error}=await cloudClient.rpc('battle_room_enter',{p_room_code:options.matchmaking?null:code,p_matchmaking:!!options.matchmaking,p_env:STAGE?'stg':'pub'});if(error&&/p_env|function|404/.test(String(error.message||error.code||''))){const r2=await cloudClient.rpc('battle_room_enter',{p_room_code:options.matchmaking?null:code,p_matchmaking:!!options.matchmaking});rows=r2.data;error=r2.error}if(error||!Array.isArray(rows)||!rows[0]){",1,'rpc env')
rep("    if(BT!==game){cloudClient.removeChannel(ch);return}game.connected=true;btSend();render();\n    if(game.mm)game.mmFallbackTimer",
    "    if(BT!==game){cloudClient.removeChannel(ch);return}game.connected=true;btSend();render();\n    startRoomPoll(game);\n    if(game.mm)game.mmFallbackTimer",1,'startRoomPoll')
poll = r"""/* 房間輪詢：真人房每 2.5 秒用 RPC 再確認一次房間狀態（RPC 會回傳自己房間的 status）。
   1. 等待中的房主：確認同學已加入（status=playing）就重新廣播自己的狀態；
   2. 還沒看到對手時，兩邊都每 2.5 秒重送一次，避免任何一方的第一則廣播漏掉就永遠卡在等待畫面。 */
function startRoomPoll(game){
  if(!game||game.bot||game.pollT||!cloudClient)return;
  game.pollT=setInterval(async function(){
    if(BT!==game||game.over){clearInterval(game.pollT);game.pollT=null;return}
    if(game.opp){clearInterval(game.pollT);game.pollT=null;if(view==='battle')render();return}
    try{
      const res=await cloudClient.rpc('battle_room_enter',{p_room_code:null,p_matchmaking:!!game.mm,p_env:STAGE?'stg':'pub'});
      const r=res.data&&res.data[0];
      if(BT!==game||game.over)return;
      if(r&&r.room_id===game.roomId){if(r.role)game.role=r.role;if(r.status==='playing'){game.resend=(game.resend||0)+1;game.force=1;btSend()}}
    }catch(e){}
  },2500)}
function stopRoomPoll(game){if(game&&game.pollT){clearInterval(game.pollT);game.pollT=null}}
async function btJoin(code,options={}){"""
rep("async function btJoin(code,options={}){", poll, 1, 'poll fn')
rep("function btLeave(){mmStop();if(BT&&BT.mmFallbackTimer)clearTimeout(BT.mmFallbackTimer);","function btLeave(){mmStop();if(BT){stopRoomPoll(BT);if(BT.mmFallbackTimer)clearTimeout(BT.mmFallbackTimer)}",1,'btLeave poll')
rep("function btEnd(r){if(BT.over)return;BT.over=r;","function btEnd(r){if(BT.over)return;BT.over=r;stopRoomPoll(BT);",1,'btEnd poll')
# bot / AI: no poll needed (bot games never call startRoomPoll)

# ---------------- 20. waiting screen text ----------------
rep("`<div class=\"ft r wait\"><div class=\"fn\">等對手進來…</div><div class=\"note\">把代碼 <b>${esc(BT.code)}</b> 傳給同學</div></div>`",
    "`<div class=\"ft r wait\"><div class=\"fn\">${BT.mm?'正在配對同學…':'等對手進來…'}</div><div class=\"note\">${BT.mm?'已在配對大廳等待（最多 45 秒）':'把代碼 <b>'+esc(BT.code)+'</b> 傳給同學'}</div></div>`",1,'wait ui')
rep("每場 ${BHN} 瓶，按一下 +${BHEAL} 血（橘色勇者 +20）","每場 ${BHN} 瓶（橘色勇者 4 瓶），按一下 +${BHEAL} 血（橘色勇者 +20）",1,'help potion')

# ---------------- 21. changelog ----------------
rep("const CHANGELOG=[{v:'2026-12-12',","const CHANGELOG=[{v:'2026-12-17',t:'12/17 更新',items:['🦸 新角色：時間大師（時間錨點）、火焰老爺（灼燒）','⚔️ 角色平衡：橘色勇者 4 瓶藥水、藍色騎士減傷 20%、森林弓手 20% 暴擊、星光魔法師封印對手 5 秒、單字機器人自己換簡單題','✏️ 測驗結束後可以直接修改剛才答過的題目中文與難度','🔎 修正「隨機配對」有時卡在等待畫面：加入房間輪詢與狀態重送','🧪 新增測試版網址 /staging/（排行榜唯讀、房間獨立）']},{v:'2026-12-12',",1,'changelog')

open(P,'w',encoding='utf-8').write(h)
print('OK',len(log),'edits:',log)
