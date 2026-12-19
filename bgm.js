/* 詞窮必敗・背景音樂與音效（獨立檔，index.html 只用一行 <script src="bgm.js"></script> 載入）
   - 主畫面與一般頁面：bgm/bgm_home_xmas.mp3；對戰畫面：bgm/bgm_battle_xmas.mp3
   - 用到哪首才建立／載入哪首（lazy loading），音量 0.35、循環播放
   - 對戰畫面先安靜，等倒數歸零呼叫 BGM.go() 才開始播戰鬥音樂
   - 瀏覽器擋自動播放時，等使用者第一次點畫面再播
   - 右下角小喇叭開關，狀態存在 localStorage「bgmMute」；也控制倒數音效與語音
   對外：BGM.go()、BGM.beep(頻率,秒數,音量)、BGM.say(文字)、BGM.muted() */
(function () {
'use strict';
const BASE = /測試版/.test(document.title) ? '../' : '';   // 測試版頁面在 staging/ 底下
const SRC = { home: BASE + 'bgm/bgm_home_xmas.mp3', battle: BASE + 'bgm/bgm_battle_xmas.mp3' };
const VOL = 0.35, KEY = 'bgmMute';
const tracks = {};            // 只在第一次需要時建立
let want = '', cur = '', battleGo = false, unlocked = false, btn = null, ac = null;
let muted = false; try { muted = localStorage.getItem(KEY) === '1'; } catch (e) {}

function track(k) {
  if (!tracks[k]) { const a = new Audio(); a.loop = true; a.volume = VOL; a.preload = 'auto'; a.src = SRC[k]; tracks[k] = a; }
  return tracks[k];
}
function stopAll(except) { for (const k in tracks) if (k !== except) { try { tracks[k].pause(); } catch (e) {} } }
function apply() {
  if (muted || !want) { stopAll(''); cur = ''; return; }
  stopAll(want);
  const a = track(want);
  if (cur !== want) { cur = want; }
  if (a.paused) { const p = a.play(); if (p && p.catch) p.catch(() => { unlocked = false; }); }
}
/* 依畫面決定要哪首：有 .arena 就是對戰（倒數期間安靜） */
function scene() {
  const inBattle = !!document.querySelector('.arena');
  if (!inBattle) battleGo = false;
  const next = inBattle ? (battleGo ? 'battle' : '') : 'home';
  if (next !== want) { want = next; apply(); }
}
function onFirstTap() {
  unlocked = true;
  try { if (ac && ac.state === 'suspended') ac.resume(); } catch (e) {}
  if (want && !muted) { const a = track(want); if (a.paused) a.play().catch(() => {}); }
}
function draw() {
  if (!btn) return;
  btn.textContent = muted ? '🔇' : '🔊';
  btn.setAttribute('aria-label', muted ? '開啟音樂與音效' : '關閉音樂與音效');
  btn.title = btn.getAttribute('aria-label');
}
function mountBtn() {
  if (btn || !document.body) return;
  btn = document.createElement('button');
  btn.type = 'button'; btn.id = 'bgmToggle';
  btn.style.cssText = 'position:fixed;right:10px;bottom:calc(58px + env(safe-area-inset-bottom));z-index:40;width:34px;height:34px;border-radius:50%;border:1px solid rgba(255,255,255,.55);background:rgba(15,23,42,.55);color:#fff;font-size:16px;line-height:1;padding:0;display:flex;align-items:center;justify-content:center;cursor:pointer;-webkit-tap-highlight-color:transparent';
  btn.addEventListener('click', e => {
    e.stopPropagation();
    muted = !muted; try { localStorage.setItem(KEY, muted ? '1' : '0'); } catch (er) {}
    if (muted) { try { speechSynthesis.cancel(); } catch (er) {} }
    draw(); apply();
  });
  document.body.appendChild(btn); draw();
}
function audioCtx() {
  if (!ac) { const C = window.AudioContext || window.webkitAudioContext; if (!C) return null; ac = new C(); }
  if (ac.state === 'suspended') { try { ac.resume(); } catch (e) {} }
  return ac;
}
const BGM = {
  muted: () => muted,
  go() { battleGo = true; scene(); if (want === 'battle') apply(); },
  beep(freq, dur, vol) {
    if (muted) return; const c = audioCtx(); if (!c) return;
    try {
      const t = c.currentTime, o = c.createOscillator(), g = c.createGain();
      o.type = 'triangle'; o.frequency.setValueAtTime(freq || 880, t);
      g.gain.setValueAtTime(0.0001, t); g.gain.exponentialRampToValueAtTime(vol || 0.25, t + 0.01);
      g.gain.exponentialRampToValueAtTime(0.0001, t + (dur || 0.15));
      o.connect(g); g.connect(c.destination); o.start(t); o.stop(t + (dur || 0.15) + 0.02);
    } catch (e) {}
  },
  say(text) {
    if (muted || !('speechSynthesis' in window)) return;
    try { const u = new SpeechSynthesisUtterance(String(text)); u.lang = 'zh-TW'; u.rate = 1.25; u.volume = 0.9; speechSynthesis.speak(u); } catch (e) {}
  }
};
window.BGM = BGM;
function start() {
  mountBtn(); scene();
  new MutationObserver(scene).observe(document.body, { childList: true, subtree: true });
  ['pointerdown', 'keydown', 'touchstart'].forEach(ev => document.addEventListener(ev, onFirstTap, { capture: true, passive: true }));
  document.addEventListener('visibilitychange', () => { if (document.hidden) stopAll(''); else if (want && !muted) apply(); });
}
if (document.body) start(); else document.addEventListener('DOMContentLoaded', start);
})();
