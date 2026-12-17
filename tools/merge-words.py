#!/usr/bin/env python3
"""合併外部字表（Gemini 轉檔）與既有 336 字。

規則：
- 既有字的 pos / zh / ex / exz 只要非空就保留（舊例句視為較好）；空欄位才用新字表補。
- 標籤沿用新字表（依檔案分級）；既有字若不在新字表，補進 words_basic。
- 每字帶 lv（0 簡單 / 1 普通 / 2 困難 / 3 極難 / 4 地獄）：檔案預設值 words_basic=0、words_exam=1、words_adv=3；
  index.html 內 DIFF_BASE 的既有難度優先（由前端套用）。
用法：python3 tools/merge-words.py <舊字表.json> <新 basic> <新 exam> <新 adv> <輸出資料夾>
"""
import json, sys, re, pathlib
from collections import OrderedDict

old_f, *news, outdir = sys.argv[1:]
out = pathlib.Path(outdir)

# 既有字難度（DIFF_BASE），用來決定舊有、新字表沒收錄的字放哪個檔案
html = pathlib.Path(outdir).parent.joinpath('index.html').read_text()
DIFF = json.loads(re.search(r'const DIFF_BASE=(\{.*?\});', html, re.S).group(1))

old = json.loads(pathlib.Path(old_f).read_text())['words']
oldmap = {r['w'].lower(): r for r in old}

FILES = [
    ('words_basic.json', 0, 'Lv1–2', '簡單・普通', 'words_basic'),
    ('words_exam.json', 1, 'Lv3–4', '普通・困難', 'words_exam'),
    ('words_adv.json', 3, 'Lv5–6', '極難・地獄', 'words_adv'),
]
res = OrderedDict()
stats = {'kept_old_ex': 0, 'filled_ex': 0}
seen = set()
for (name, dflt_lv, lv_range, lv_label, cat), src in zip(FILES, news):
    rows = []
    for r in json.loads(pathlib.Path(src).read_text())['words']:
        k = r['w'].lower()
        if k in seen:
            raise SystemExit(f'跨檔重複單字：{r["w"]}')
        seen.add(k)
        o = oldmap.get(k)
        row = {'w': r['w'], 'pos': (r.get('pos') or '').strip(), 'zh': (r.get('zh') or '').strip(),
               'ex': (r.get('ex') or '').strip(), 'exz': (r.get('exz') or '').strip(),
               'tags': list(r.get('tags') or ['日常高頻']), 'lv': dflt_lv, 'lvRange': lv_range}
        if o:
            if o.get('ex', '').strip():
                row['ex'] = o['ex'].strip(); stats['kept_old_ex'] += 1
            if o.get('exz', '').strip():
                row['exz'] = o['exz'].strip()
            row['pos'] = o.get('pos', '').strip() or row['pos']
            row['zh'] = o.get('zh', '').strip() or row['zh']
            for fld in ('ex', 'exz'):
                if not row[fld] and o.get(fld):
                    row[fld] = o[fld].strip()
        if not row['ex']:
            stats['filled_ex'] += 1
        rows.append(row)
    res[name] = rows

# 舊字表中新字表沒收錄的字，補進 words_basic（難度沿用 DIFF_BASE）
extra = []
for r in old:
    k = r['w'].lower()
    if k in seen:
        continue
    seen.add(k)
    lv = DIFF.get(r['w'].strip(), 1)
    extra.append({'w': r['w'], 'pos': r.get('pos', ''), 'zh': r.get('zh', ''), 'ex': r.get('ex', ''), 'exz': r.get('exz', ''),
                  'tags': ['日常高頻'], 'lv': lv, 'lvRange': 'Lv1–2'})
res['words_basic.json'] += extra

for (name, dflt_lv, lv_range, lv_label, cat) in FILES:
    data = {'v': 2, 'category': cat, 'lvRange': lv_range, 'lvLabel': lv_label,
            'count': len(res[name]), 'words': res[name]}
    (out / name).write_text(json.dumps(data, ensure_ascii=False, separators=(',', ':')) + '\n')
    print(f'{name}: {len(res[name])}')
print('保留舊例句', stats['kept_old_ex'], '補缺漏例句', stats['filled_ex'], '舊字補進 basic', len(extra), '合計', len(seen))
