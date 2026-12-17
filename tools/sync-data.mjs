#!/usr/bin/env node
/*
 * 勇士學英文 資料檔同步工具（v2.7）
 *
 * 用法（在 repo 根目錄）：
 *   node tools/sync-data.mjs export            從 index.html 內建資料匯出 data/*.json（首次建立或重設）
 *   node tools/sync-data.mjs export staging    匯出到 data/staging/*.json（測試版用）
 *   node tools/sync-data.mjs check             檢查 data/*.json 格式（Claude 產出後先跑這個）
 *   node tools/sync-data.mjs promote           把 data/staging/*.json 複製成 data/*.json（測試版確認沒問題後，隔日同步到公開版）
 *
 * 檔案格式（Claude 只需要產出這三個純資料檔）：
 *   data/heroes.json  { "h10": { "name": "時間大師", "price": 200, "desc": "…", "style": {…} } }
 *   data/words.json   { "v": 1, "words": [ { "w": "ability", "pos": "n.", "zh": "能力", "ex": "She has…", "exz": "她有能力…" } ] }
 *   data/shop.json    { "bgs": { "b1": { "name": "沙漠", "price": 40, "desc": "…" } }, "heroPrice": 30, … }
 *   網頁載入順序：data/staging/（測試版）→ data/（公開版）→ index.html 內建備援。
 */
import fs from 'node:fs';
import path from 'node:path';
import vm from 'node:vm';

const ROOT = process.cwd();
const HTML = path.join(ROOT, 'index.html');
const mode = process.argv[2] || 'export';
const target = process.argv[3] === 'staging' ? 'staging' : '';
const outDir = path.join(ROOT, 'data', target);

function read(p) { return fs.readFileSync(p, 'utf8'); }

function extractDefaults() {
  const h = read(HTML);
  const heroesSrc = h.match(/const HEROES_DEF=(\{[\s\S]*?\n h\d+:\[[^\n]*\]\});/);
  if (!heroesSrc) throw new Error('找不到 HEROES_DEF');
  const heroes = vm.runInNewContext('(' + heroesSrc[1] + ')', {});
  const wordsSrc = h.match(/return `([\s\S]*?)`\}\)\(\);\nconst DIFF_BASE=/);
  if (!wordsSrc) throw new Error('找不到 WORDS_RAW');
  const words = wordsSrc[1].split('\n').filter(Boolean).map(line => {
    const [w, pos, zh, ex, exz] = line.split('|');
    return { w, pos: pos || '', zh: zh || '', ex: ex || '', exz: exz || '' };
  });
  const bgsSrc = h.match(/const BGS=\{([\s\S]*?)\};\nconst BGBOT=/);
  const stub = () => '';
  const BGS = vm.runInNewContext('(function(SVGBG,LG,STARS){return {' + bgsSrc[1] + '}})', { SVGBG: stub, LG: stub, STARS: stub })(stub, stub, stub);
  const bgs = {};
  for (const [k, v] of Object.entries(BGS)) bgs[k] = { name: v[0], price: v[1], desc: v[2] };
  const objLine = (name) => {
    const m = h.match(new RegExp('const ' + name + '=(\\{[^\\n]*\\});'));
    if (!m) throw new Error('找不到 ' + name);
    return vm.runInNewContext('(' + m[1] + ')', {});
  };
  const FR = objLine('FR'), TT = objLine('TT'), AVBUY = objLine('AVBUY');
  const frames = {}, titles = {}, avatars = {};
  for (const [k, v] of Object.entries(FR)) frames[k] = { name: v[0], price: v[1] };
  for (const [k, v] of Object.entries(TT)) titles[k] = { name: v[0], price: v[1] };
  for (const [k, v] of Object.entries(AVBUY)) avatars[k] = { name: v[0], price: v[1], desc: v[2] || '' };
  const vp = h.match(/let VPRICE=(\d+);/);
  return { heroes, words, shop: { heroPrice: vp ? +vp[1] : 30, bgs, frames, titles, avatars } };
}

function toHeroesJson(H) {
  const o = {};
  for (const [k, v] of Object.entries(H)) o[k] = { name: v[0], price: v[1], desc: v[2], style: v[3] };
  return o;
}

function validate(name, data) {
  const errs = [];
  if (name === 'heroes.json') {
    for (const [k, v] of Object.entries(data)) {
      if (!/^h\d{1,2}$/.test(k)) errs.push(`角色 id「${k}」要用 h + 數字（例如 h12）`);
      if (typeof v.name !== 'string' || !v.name) errs.push(`${k}.name 必須是文字`);
      if (!(v.price >= 0)) errs.push(`${k}.price 必須是 0 以上的數字`);
      if (typeof v.desc !== 'string') errs.push(`${k}.desc 必須是文字`);
    }
  } else if (name === 'words.json') {
    const seen = new Set();
    for (const r of data.words || []) {
      if (!r.w) { errs.push('有一筆單字缺少 w'); continue; }
      const k = r.w.toLowerCase();
      if (seen.has(k)) errs.push(`單字重複：${r.w}`);
      seen.add(k);
      if (!r.zh) errs.push(`${r.w} 缺少 zh（中文意思）`);
    }
  } else if (/^words_(basic|exam|adv)\.json$/.test(name)) {
    const seen = new Set();
    for (const r of data.words || []) {
      if (!r.w) { errs.push('有一筆單字缺少 w'); continue; }
      const k = r.w.toLowerCase();
      if (seen.has(k)) errs.push(`單字重複：${r.w}`);
      seen.add(k);
      if (!r.zh) errs.push(`${r.w} 缺少 zh（中文意思）`);
      if (r.tags != null && (!Array.isArray(r.tags) || r.tags.some(t => typeof t !== 'string'))) errs.push(`${r.w} 的 tags 必須是字串陣列`);
      if (r.lv != null && !(Number.isInteger(r.lv) && r.lv >= 0 && r.lv <= 4)) errs.push(`${r.w} 的 lv 必須是 0～4 的整數`);
    }
    if (data.count != null && data.count !== (data.words || []).length) errs.push(`count（${data.count}）不等於 words 數量（${(data.words || []).length}）`);
  } else if (name === 'shop.json') {
    for (const g of ['bgs', 'frames', 'titles', 'avatars'])
      for (const [k, v] of Object.entries(data[g] || {})) if (!(v.price >= 0)) errs.push(`${g}.${k}.price 必須是 0 以上的數字`);
  }
  return errs;
}

const writeJson = (dir, f, o) => { fs.mkdirSync(dir, { recursive: true }); fs.writeFileSync(path.join(dir, f), JSON.stringify(o, null, 1) + '\n'); };

if (mode === 'export') {
  const D = extractDefaults();
  writeJson(outDir, 'heroes.json', toHeroesJson(D.heroes));
  writeJson(outDir, 'words.json', { v: 1, count: D.words.length, words: D.words });
  writeJson(outDir, 'shop.json', D.shop);
  console.log(`已匯出到 ${path.relative(ROOT, outDir)}/：heroes.json、words.json（${D.words.length} 字）、shop.json`);
} else if (mode === 'check') {
  let bad = 0;
  for (const dir of [path.join(ROOT, 'data'), path.join(ROOT, 'data', 'staging')]) {
    for (const f of ['heroes.json', 'shop.json', 'words_basic.json', 'words_exam.json', 'words_adv.json', 'idioms.json', 'grammar.json']) {
      const p = path.join(dir, f);
      if (!fs.existsSync(p)) continue;
      let data;
      try { data = JSON.parse(read(p)); } catch (e) { console.log(`✗ ${path.relative(ROOT, p)}：JSON 格式錯誤（${e.message}）`); bad++; continue; }
      const errs = validate(f, data);
      console.log(`${errs.length ? '✗' : '✓'} ${path.relative(ROOT, p)}${errs.length ? '：\n  - ' + errs.slice(0, 20).join('\n  - ') : ''}`);
      if (errs.length) bad++;
    }
  }
  process.exit(bad ? 1 : 0);
} else if (mode === 'promote') {
  for (const f of ['heroes.json', 'shop.json', 'words_basic.json', 'words_exam.json', 'words_adv.json', 'idioms.json', 'grammar.json']) {
    const s = path.join(ROOT, 'data', 'staging', f), d = path.join(ROOT, 'data', f);
    if (fs.existsSync(s)) { fs.copyFileSync(s, d); console.log(`已同步 ${f}（測試版 → 公開版）`); }
  }
} else {
  console.log('用法：node tools/sync-data.mjs export|check|promote [staging]');
}
