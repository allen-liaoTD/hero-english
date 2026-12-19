/* 勇士學英文・聖誕節造型（獨立檔，不改 index.html、hero-art.js）。要先載入 hero-art.js，再載入這個檔。
   - HX_XMAS.art(HEROES,kind,mode,bot,hk,ov)：跟 HX_ART 一樣，但角色多戴聖誕帽、圍巾（機器人不加）
   - HX_XMAS.dress(svg)：把聖誕帽、圍巾加到已經畫好的角色 SVG 字串
   - HX_XMAS.mount(el)：把雪夜城堡背景放進 el（el 會加上 .bg-xmas）；HX_XMAS.unmount(el) 拿掉
   - HX_XMAS.season(date)：12/1～12/26 回傳 true
   樣式在 xmas.css。 */
(function () {
'use strict';
const HACC_XMAS=()=>`<path d="M33 27q2-22 27-23q22 0 34 15q6 8 3 16l-6-2q0-6-5-10q-8-6-26-6q-18 2-21 12z" fill="#dc2626"/><path d="M60 4q8 1 14 4" stroke="#fff" stroke-width="1.5" opacity=".35" fill="none"/><circle cx="94" cy="36" r="6" fill="#fff" stroke="#e2e8f0"/><path d="M29 31q31-14 62 0v7q-31-13-62 0z" fill="#fff" stroke="#e2e8f0"/>
<path d="M37 70q23 10 46 0l2 8q-25 11-50 0z" fill="#dc2626" stroke="#991b1b" stroke-width="1.2"/><path d="M42 73v6M50 75v6M58 76v6M66 76v6M74 75v6" stroke="#fff" stroke-width="1.2" opacity=".5"/><path d="M40 76l-4 22h9l2-21z" fill="#dc2626" stroke="#991b1b" stroke-width="1.2"/><path d="M36.5 95h9" stroke="#fff" stroke-width="2.4"/><path d="M37 98v4M39.5 98v4M42 98v4M44.5 98v4" stroke="#fff" stroke-width="1.4" stroke-linecap="round"/>
<circle cx="72" cy="81" r="3" fill="#fbbf24" stroke="#92400e" stroke-width=".8"/><path d="M71 82.3h2" stroke="#92400e" stroke-width=".8"/><path d="M18 18h8M22 14v8M19 15l6 6M25 15l-6 6" stroke="#e0f2fe" stroke-width="1.2" stroke-linecap="round"/>`;
const XMAS_BG=`<svg class="bg xbg" viewBox="0 0 400 450" preserveAspectRatio="xMidYMid slice" aria-hidden="true"><defs><linearGradient id="gxs" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="#0f1638"/><stop offset=".55" stop-color="#2a2463"/><stop offset="1" stop-color="#4b3b84"/></linearGradient><mask id="gxk"><rect width="400" height="450" fill="#fff"/><circle cx="341" cy="63" r="22" fill="#000"/></mask><radialGradient id="gxm"><stop offset="0" stop-color="#fff8dc" stop-opacity=".45"/><stop offset="1" stop-color="#fff8dc" stop-opacity="0"/></radialGradient></defs>
<rect width="400" height="450" fill="url(#gxs)"/>
<g fill="#fff"><circle class="st" cx="40" cy="40" r="1.4"/><circle class="st b" cx="110" cy="90" r="1"/><circle class="st" cx="170" cy="30" r="1.2"/><circle class="st b" cx="240" cy="70" r="1"/><circle class="st" cx="280" cy="130" r="1.3"/><circle class="st b" cx="380" cy="150" r="1"/><circle class="st" cx="60" cy="150" r="1"/><circle class="st b" cx="210" cy="160" r="1.2"/></g>
<circle cx="330" cy="70" r="55" fill="url(#gxm)"/><circle cx="330" cy="70" r="26" fill="#fff6d5" mask="url(#gxk)"/>
<g class="sl" fill="#120f2e" stroke="#fde68a" stroke-opacity=".45" stroke-width=".8"><path d="M0 14q2-8 10-8l8-4 1 3-4 2 6 2q3 4 0 8h-4l-2 6h-3l1-6h-6l-2 6h-3l1-6q-3-1-3-3z"/><path d="M15 2l-2-5M17 2l2-5M14-3l-2-2M18-3l2-2"/><circle cx="19" cy="6" r="1.4" fill="#ff4d4d" stroke="none"/><path d="M-28 16q2-8 10-8l8-4 1 3-4 2 6 2q3 4 0 8h-4l-2 6h-3l1-6h-6l-2 6h-3l1-6q-3-1-3-3z"/><path d="M-13 4l-2-5M-11 4l2-5"/><path d="M-62 10h22q4 0 4 6l-2 6h-22q-6 0-6-6z"/><path d="M-66 25h30q3 0 4-3" fill="none"/><circle cx="-52" cy="4" r="6"/><path d="M-57 0q5-10 12-3l3-1-2 4z"/><path d="M-38 14L-6 12M-38 16L-30 16" fill="none"/></g>
<path d="M0 300 Q70 230 150 280 T300 260 T400 270 V450 H0z" fill="#c9d8ee"/>
<path d="M0 340 Q100 290 200 330 T400 320 V450 H0z" fill="#e3ecf8"/>
<g transform="translate(0 40)"><g fill="#7b88ab"><rect x="166" y="226" width="68" height="64"/><rect x="154" y="210" width="18" height="80"/><rect x="228" y="210" width="18" height="80"/><rect x="190" y="198" width="20" height="40"/><path d="M152 210l11-20 11 20zM226 210l11-20 11 20zM188 198l12-22 12 22z" fill="#b13a12"/><rect x="190" y="258" width="20" height="32" rx="10" fill="#3d4a68"/><g fill="#ffd36b" opacity=".85"><rect x="160" y="222" width="6" height="8"/><rect x="234" y="222" width="6" height="8"/><rect x="197" y="210" width="6" height="8"/></g></g>
<g fill="#fff"><path d="M156 203l7-13 7 13q-3-2-5 1q-2-3-4 0q-3-3-5-1z"/><path d="M230 203l7-13 7 13q-3-2-5 1q-2-3-4 0q-3-3-5-1z"/><path d="M192 190l8-14 8 14q-3-2-5 1q-2-3-4 0q-3-3-7-1z"/><path d="M166 226h68v3q-6 3-12 0q-8 4-16 0q-8 4-16 0q-8 4-12 0q-6 3-12 0z"/><path d="M154 210h18v3q-5 3-9 0q-5 3-9 0zM228 210h18v3q-5 3-9 0q-5 3-9 0zM190 198h20v3q-5 3-10 0q-5 3-10 0z"/></g>
<circle cx="200" cy="267" r="6" fill="none" stroke="#166534" stroke-width="3.2"/><g fill="#ef4444"><circle cx="196" cy="263" r="1.1"/><circle cx="205" cy="266" r="1.1"/><circle cx="199" cy="272" r="1.1"/><path d="M200 273l-4 4 1-5zM200 273l4 4-1-5z"/></g>
<path d="M156 232q11 6 22 0t22 0t22 0t22 0" stroke="#3a2a10" stroke-width=".8" fill="none"/><g fill="#ffd36b"><circle class="xl" cx="161" cy="234.5" r="1.8"/><circle class="xl b" cx="172" cy="234.5" r="1.8"/><circle class="xl" cx="183" cy="234.5" r="1.8"/><circle class="xl b" cx="194" cy="234.5" r="1.8"/><circle class="xl" cx="205" cy="234.5" r="1.8"/><circle class="xl b" cx="216" cy="234.5" r="1.8"/><circle class="xl" cx="227" cy="234.5" r="1.8"/><circle class="xl b" cx="238" cy="234.5" r="1.8"/></g></g>
<g transform="translate(296 268)"><rect x="-4" y="54" width="8" height="10" fill="#5b3a1a"/><path d="M0 0l-16 26h8l-14 18h9l-15 14h56l-15-14h9l-14-18h8z" fill="#166534"/><path d="M-12 26h24M-16 44h32" stroke="#fff" stroke-width="2" opacity=".85"/><g><circle cx="-6" cy="20" r="2.2" fill="#ef4444"/><circle cx="7" cy="32" r="2.2" fill="#fbbf24"/><circle cx="-9" cy="38" r="2.2" fill="#60a5fa"/><circle cx="10" cy="50" r="2.2" fill="#ef4444"/><circle cx="-14" cy="52" r="2.2" fill="#fbbf24"/><circle cx="1" cy="46" r="2.2" fill="#f472b6"/></g><path class="xl" d="M0-9l2.6 5.4 5.9.8-4.3 4.1 1 5.9L0 4.4l-5.2 2.8 1-5.9-4.3-4.1 5.9-.8z" fill="#fde047"/></g>
<path d="M132 334q68-22 136 0q-8 10-68 12q-60-2-68-12z" fill="#f1f6fd"/><path d="M270 334q26-10 52 0q-26 7-52 0z" fill="#f1f6fd"/><path d="M0 395 Q120 360 240 392 T400 385 V450 H0z" fill="#f8fbff"/>

<g fill="#1f3b4d"><path d="M40 300l-14 34h28zM58 306l-11 26h22zM360 328l-13 32h26zM376 334l-9 22h18z"/></g><g fill="#fff"><path d="M40 300l-5 12q5-2 10 0zM360 328l-5 12q5-2 10 0z"/></g></svg>`;
function dress(svg){
  if(typeof svg!=='string'||!svg||svg.indexOf('id="bm')>=0)return svg;
  let i=-1;const m=svg.indexOf('class="hx-ms"');
  if(m>=0){const e=svg.indexOf('/>',m)+2,l1=svg.indexOf('\n',e);if(l1>=0)i=svg.indexOf('\n',l1+1)}
  if(i<0)i=svg.lastIndexOf('</svg>');if(i<0)return svg;
  return svg.slice(0,i)+HACC_XMAS()+svg.slice(i)}
window.HX_XMAS={
  acc:HACC_XMAS,bg:XMAS_BG,dress,
  art:function(){try{return dress(window.HX_ART?window.HX_ART.apply(null,arguments):'')}catch(e){console.warn('HX_XMAS',e);return ''}},
  mount:function(el){if(!el||el.querySelector(':scope>.xbg'))return;el.classList.add('bg-xmas');el.insertAdjacentHTML('afterbegin',XMAS_BG)},
  unmount:function(el){if(!el)return;el.classList.remove('bg-xmas');const s=el.querySelector(':scope>.xbg');if(s)s.remove()},
  season:function(d){d=d||new Date();return d.getMonth()===11&&d.getDate()<=26}
};
})();
