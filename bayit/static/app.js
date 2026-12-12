/* Bayit — dependency-free UI. All persisted calculations happen in Python. */
'use strict';
const paths = {
  home:'m3 10 9-7 9 7v10a1 1 0 0 1-1 1H4a1 1 0 0 1-1-1V10Z M9 21V12h6v9',
  grid:'M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z',
  users:'M16 21v-2a4 4 0 0 0-4-4H6a4 4 0 0 0-4 4v2 M16 3a4 4 0 0 1 0 8 M22 21v-2a4 4 0 0 0-3-3.87 M13 7a4 4 0 1 1-8 0 4 4 0 0 1 8 0Z',
  receipt:'M5 3h14v19l-3-2-4 2-4-2-3 2V3Z M8 7h8 M8 11h8 M8 15h5',
  pie:'M21 12a9 9 0 1 1-9-9v9h9Z M15 3a9 9 0 0 1 6 6h-6V3Z',
  history:'M3 11a9 9 0 1 1 2.5 7 M3 4v7h7 M12 7v5l3 2',
  plus:'M12 5v14 M5 12h14', calendar:'M8 2v4 M16 2v4 M3 10h18 M5 4h14a2 2 0 0 1 2 2v14a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2V6a2 2 0 0 1 2-2Z',
  electricity:'m13 2-9 12h7l-1 8 10-12h-7l1-8Z',
  water:'M12 2S4 11 4 15a8 8 0 0 0 16 0c0-4-8-13-8-13Z M8 15a4 4 0 0 0 4 4',
  wallet:'M3 6a2 2 0 0 1 2-2h14v4 M3 6v13a2 2 0 0 0 2 2h16V8H5a2 2 0 0 1-2-2Z M21 12h-5v5h5',
  check:'m5 12 4 4L19 6', circleCheck:'M22 11v1a10 10 0 1 1-6-9 M22 4 12 14l-3-3',
  clock:'M12 8v4l3 2 M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0Z',
  info:'M12 11v6 M12 7h.01 M22 12a10 10 0 1 1-20 0 10 10 0 0 1 20 0Z',
  close:'m6 6 12 12 M6 18 18 6', edit:'m16 3 5 5 M3 21l5-1L21 7a2.12 2.12 0 0 0-5-3L3 17v4Z',
  trash:'M3 6h18 M9 6V3h6v3 M5 6l1 15h12l1-15 M10 10v7 M14 10v7',
  search:'M21 21l-5-5 M18 10a8 8 0 1 1-16 0 8 8 0 0 1 16 0Z',
  sprout:'M12 22V12 M12 17C4 17 3 12 3 7c5 0 9 2 9 8 M12 12C12 6 15 3 21 3c0 6-3 9-9 9',
  shield:'M12 3 3 7v5c0 5 9 10 9 10s9-5 9-10V7l-9-4Z m-4 9 3 3 5-5',
  lock:'M6 10V7a6 6 0 0 1 12 0v3 M5 10h14v12H5V10Z M12 14v4',
  spark:'m12 3 2.5 6.5L21 12l-6.5 2.5L12 21l-2.5-6.5L3 12l6.5-2.5L12 3Z',
};
const icon = name => `<span class="icon" aria-hidden="true"><svg viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-linecap="round" stroke-linejoin="round"><path d="${paths[name] || paths.info}"/></svg></span>`;
document.querySelectorAll('[data-icon]').forEach(el => el.innerHTML = icon(el.dataset.icon));
const esc = value => String(value ?? '').replace(/[&<>"']/g, ch => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[ch]));
const money = (cents, compact=false) => `<span class="money"><span class="currency">₪</span><span>${(cents / 100).toLocaleString('he-IL',{minimumFractionDigits:compact && cents % 100 === 0 ? 0 : 2,maximumFractionDigits:2})}</span></span>`;
const dateObj = value => new Date(`${value.slice(0,10)}T12:00:00`);
const shortDate = value => dateObj(value).toLocaleDateString('he-IL',{day:'2-digit',month:'2-digit',year:'2-digit'});
const longDate = value => dateObj(value).toLocaleDateString('he-IL',{day:'numeric',month:'long',year:'numeric'});
const monthName = value => dateObj(`${value.slice(0,7)}-01`).toLocaleDateString('he-IL',{month:'long',year:'numeric'});
const range = bill => `<span class="date-range">${shortDate(bill.start)} – ${shortDate(bill.finish)}</span>`;
const initials = name => name.trim().split(/\s+/).map(p=>p[0]).slice(0,2).join('');
const person = a => `<div class="person"><span class="avatar ${esc(a.color)}">${esc(initials(a.name))}</span><span><strong>${esc(a.name)}</strong></span></div>`;
const typeName = type => type === 'water' ? 'מים' : 'חשמל';
const typeIcon = type => `<span class="bill-icon ${esc(type)}">${icon(type)}</span>`;
const statusNames = {paid:'שולם',unpaid:'ממתין לתשלום',partial:'שולם חלקית',unallocated:'ללא חלוקה'};
const badge = bill => `<span class="badge ${bill.status}">${bill.status==='paid'?icon('check'):''}${statusNames[bill.status]}</span>`;
const sum = (items,key) => items.reduce((n,item)=>n+item[key],0);
const main = document.querySelector('#main');
const modal = document.querySelector('#modal');
const publicDemo = document.body.hasAttribute('data-public-demo');
let state = {roommates:[],bills:[],today:new Date().toISOString().slice(0,10),demo:false};
let selectedMonth = '';
let billKind = 'all';
let billSearch = '';
let historyFilters = {type:'all',status:'all',from:'',to:''};
let busy = false;
let toastTimer;
const titles = {dashboard:'סקירה כללית',roommates:'השותפים',bills:'החשבונות',breakdown:'חלוקת תשלומים',history:'היסטוריה'};

async function api(path, method='GET', data) {
  const response = await fetch(`/api${path}`,{method,headers:{'Content-Type':'application/json','X-CSRF-Token':document.querySelector('meta[name=csrf-token]').content},body:data===undefined?undefined:JSON.stringify(data)});
  if (response.status === 401 && document.body.dataset.loginUrl) {
    window.location.replace(document.body.dataset.loginUrl);
    throw new Error('החיבור פג. יש להתחבר מחדש.');
  }
  const result = await response.json().catch(()=>({error:'לא התקבלה תשובה תקינה מהשרת.'}));
  if (!response.ok) throw new Error(result.error || 'לא ניתן לבצע את הפעולה.');
  return result;
}
async function load() {
  state = await api('/state');
  if (!selectedMonth || !state.bills.some(b=>b.finish.startsWith(selectedMonth))) selectedMonth = state.bills[0]?.finish.slice(0,7) || state.today.slice(0,7);
  document.querySelector('#roommate-count').textContent=state.roommates.length;
  document.querySelector('#demo-label').hidden=!state.demo;
  document.querySelector('#top-date').textContent=dateObj(state.today).toLocaleDateString('he-IL',{day:'numeric',month:'long',year:'numeric'});
  render();
}
function route() {
  const [page,query=''] = location.hash.slice(1).split('?');
  return {page:titles[page]?page:'dashboard',params:new URLSearchParams(query)};
}
function navigate(page,billId) {
  const hash = `#${page}${billId?`?bill=${billId}`:''}`;
  if (location.hash===hash) render(); else location.hash=hash;
}
function render() {
  const {page,params}=route();
  document.title=`${titles[page]} · בַּיִת`;
  document.querySelector('#breadcrumb-page').textContent=titles[page];
  document.querySelectorAll('[data-page]').forEach(a=>{a.classList.toggle('active',a.dataset.page===page);if(a.dataset.page===page)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current');});
  main.innerHTML=`<div class="content-enter">${({dashboard:dashboard,roommates:roommatesPage,bills:billsPage,breakdown:()=>breakdownPage(params.get('bill')),history:historyPage})[page]()}</div>`;
}
function pageHeader(title,subtitle,action='') {
  return `<div class="page-header"><div><h1>${title}</h1><p>${subtitle}</p></div><div class="header-actions">${action}</div></div>`;
}
const addBillButton = `<button class="button primary" data-action="add-bill">${icon('plus')}חשבון חדש</button>`;
const addRoommateButton = `<button class="button primary" data-action="add-roommate">${icon('plus')}הוספת שותף</button>`;
function empty(title,description,actions='',name='home') {
  return `<div class="empty-state">${icon(name)}<h2>${title}</h2><p>${description}</p><div class="empty-actions">${actions}</div></div>`;
}
function stat(label,value,note,name,positive=false) {
  return `<article class="stat-card"><div class="stat-top"><span>${label}</span><span class="stat-icon">${icon(name)}</span></div><div class="stat-number">${value}</div><div class="stat-note ${positive?'positive':''}">${positive?icon('check'):''}${note}</div></article>`;
}
function monthBills() {return state.bills.filter(b=>b.finish.startsWith(selectedMonth));}
function activeRoommates() {return state.roommates.filter(r=>r.stays.some(s=>s.start<=state.today&&(!s.finish||s.finish>=state.today)));}
function dashboard() {
  if(!state.roommates.length&&!state.bills.length) return pageHeader('ברוכים הבאים הביתה.','כל מה שצריך כדי לנהל דירה, יחד.')+`<div class="panel">${empty('דירה משותפת, התחלה פשוטה','הוסיפו את השותפים ואת תקופות המגורים שלהם. את חלוקת החשבונות נשאיר לחישוב.',addRoommateButton+`<button class="button secondary" data-action="demo">${icon('spark')}סיור עם נתוני דוגמה</button>`,'sprout')}</div>`;
  const bills=monthBills(),total=sum(bills,'amount_cents'),paid=sum(bills,'paid_cents');
  const months=[...new Set(state.bills.map(b=>b.finish.slice(0,7)))];
  const monthControl=months.length?`<select id="dashboard-month" aria-label="תקופת הסקירה">${months.map(m=>`<option value="${m}" ${m===selectedMonth?'selected':''}>${monthName(m)}</option>`).join('')}</select>`:'';
  return pageHeader('קצת סדר, הרבה שקט.','כל מה שקורה בדירה שלכם, במקום אחד.',addBillButton)+`
    <section class="hero" aria-label="ברוכים הבאים"><div class="hero-copy"><div class="eyebrow">${icon('sprout')}נעים להיות בבית</div><h2>גרים ביחד.<br>מתחשבנים בקלות.</h2><p>השותפים, החשבונות והחלוקה ההוגנת. הכול כאן, בלי אי־נעימויות.</p></div>${houseArt()}<span class="hero-badge">${icon('shield')}לכל יום יש חלק. לכל שותף יש מקום.</span></section>
    <div class="section-heading"><h2>התמונה החודשית</h2>${monthControl}</div>
    <section class="stats-grid" aria-label="סיכום חודשי">
      ${stat('סך החשבונות',money(total,true),`${bills.length} חשבונות · ${monthName(selectedMonth)}`,'receipt')}
      ${stat('ממתין לתשלום',money(total-paid,true),'היתרה להשלמה בתקופה הנבחרת','wallet')}
      ${stat('כבר שולם',money(paid,true),total?`${Math.round(paid/total*100)}% מסך החשבונות`:'עדיין אין תשלומים','circleCheck',true)}
      ${stat('שותפים בבית',activeRoommates().length,'שותפים עם תקופת מגורים פעילה','users')}
    </section>
    <div class="dashboard-grid"><section class="panel"><div class="panel-heading"><div><h2>החשבונות האחרונים</h2><p>תמונה קטנה של מה שצריך לסגור</p></div><a class="text-button" href="#bills">כל החשבונות</a></div>${billTable(state.bills.slice(0,4),'dashboard-table',true)}<div class="table-footer">${icon('shield')}הסכומים מחולקים אוטומטית לפי ימי המגורים.</div></section>
    <section class="panel dashboard-chart"><div class="panel-heading"><div><h2>הוצאות לאורך זמן</h2><p>חשבונות מים וחשמל · 6 חודשים אחרונים</p></div><span class="icon-button">${icon('pie')}</span></div>${chart()}</section></div>
    <div class="section-heading"><div><h2>לכל שותף, החלק שלו</h2><p>יתרה לתשלום · ${monthName(selectedMonth)}</p></div><a class="text-button" href="#breakdown">לפירוט החלוקה</a></div>
    <div class="balance-grid">${balances(bills)}</div>`;
}
function houseArt() {
  return `<svg class="hero-art" viewBox="0 0 260 170" fill="none" aria-hidden="true"><ellipse cx="132" cy="151" rx="105" ry="7" fill="#dbe8de"/><path d="M60 77 130 25l70 52v70H60Z" fill="#f6f8f2"/><path d="m53 79 77-57 78 57" class="line"/><path d="M66 72v75h128V72M154 40V22h18v31" class="line"/><path d="M116 147v-47h30v47" fill="#b1c7ad"/><path d="M116 147v-47h30v47M139 122h1" class="line"/><rect x="79" y="89" width="24" height="28" rx="1" fill="#e4eadb"/><path d="M79 89h24v28H79zM91 89v28M79 103h24M161 89h20v28h-20zM171 89v28M161 103h20" class="line"/><circle cx="131" cy="66" r="10" fill="#d2dfca"/><path d="M125 66h12M131 60v12" class="line"/><path d="M32 142v-37M32 123c-19 1-22-11-21-20 13-1 22 4 21 20M32 115c17 0 23-11 21-22-14 0-21 6-21 22" fill="#a6bfa2"/><path d="M21 135h23l-4 14H25z" fill="#c9ab8c"/><path d="M218 148v-31M218 134c-13 0-18-10-16-19 10 0 17 6 16 19M218 124c14 0 19-8 17-17-10 0-17 6-17 17" fill="#9eb79b"/><path d="M208 140h20l-3 10h-14z" fill="#c9ab8c"/><path d="M70 148h126M114 151h35" class="line"/><path d="M202 26h10M207 21v10M48 50h7M51.5 46.5v7" stroke="#b4c4af" stroke-linecap="round"/></svg>`;
}
function chart() {
  const latest=state.bills[0]?.finish||state.today;
  const end=dateObj(latest);const months=[];
  for(let i=5;i>=0;i--){const d=new Date(end.getFullYear(),end.getMonth()-i,1,12);const key=`${d.getFullYear()}-${String(d.getMonth()+1).padStart(2,'0')}`;const bills=state.bills.filter(b=>b.finish.startsWith(key));months.push({label:d.toLocaleDateString('he-IL',{month:'short'}),electricity:sum(bills.filter(b=>b.type==='electricity'),'amount_cents'),water:sum(bills.filter(b=>b.type==='water'),'amount_cents')});}
  const max=Math.max(10000,...months.flatMap(m=>[m.electricity,m.water]));const cap=Math.ceil(max/30000)*30000;
  return `<div class="chart-legend"><span class="legend-item"><span class="swatch"></span>חשמל</span><span class="legend-item"><span class="swatch" style="background:#cfdfd3"></span>מים</span></div><div class="chart" role="img" aria-label="${esc(months.map(m=>`${m.label}: חשמל ${m.electricity/100} שקלים, מים ${m.water/100} שקלים`).join('; '))}"><div class="chart-scale"><span>${cap/100}</span><span>${cap/150}</span><span>${cap/300}</span><span>0</span></div><div class="chart-plot">${months.map(m=>`<div class="bar-group"><span class="chart-bar" style="height:${m.electricity/cap*100}%" title="חשמל: ${m.electricity/100} ₪"></span><span class="chart-bar water" style="height:${m.water/cap*100}%" title="מים: ${m.water/100} ₪"></span><span class="chart-label">${m.label}</span></div>`).join('')}</div></div><div class="chart-summary"><span>ממוצע חודשי בתקופה</span><strong>${money(Math.round(months.reduce((a,m)=>a+m.electricity+m.water,0)/6),true)}</strong></div>`;
}
function balances(bills) {
  const people=new Map(state.roommates.map(r=>[r.id,{...r,total:0,paid:0}]));
  for(const b of bills)for(const a of b.allocations){const key=a.roommate_id??`deleted:${a.name}:${a.color}`;if(!people.has(key))people.set(key,{name:a.name,color:a.color,total:0,paid:0});const p=people.get(key);p.total+=a.amount_cents;if(a.paid_at)p.paid+=a.amount_cents;}
  return [...people.values()].map(p=>`<article class="balance-card">${person(p)}<div class="balance-amount">${money(p.total-p.paid,true)}<small>נותר לתשלום</small></div><div class="progress-track"><div class="progress-fill" style="width:${p.total?p.paid/p.total*100:0}%"></div></div><div class="balance-meta"><span>${p.paid===p.total&&p.total?'הכול מסודר':`שולם ${Math.round(p.total?p.paid/p.total*100:0)}%`}</span><span>מתוך ${money(p.total,true)}</span></div></article>`).join('')||'<p class="muted">אין שותפים לתקופה הנבחרת.</p>';
}
function billTable(bills,classes='',compact=false) {
  if(!bills.length)return empty('אין כאן חשבונות עדיין','הוסיפו חשבון מים או חשמל, ונחשב את החלק של כל שותף.',addBillButton,'receipt');
  return `<div class="table-wrap" tabindex="0" role="region" aria-label="טבלת חשבונות, ניתנת לגלילה אופקית במסך קטן"><table class="${classes}"><thead><tr><th scope="col">סוג החשבון</th><th scope="col">תקופה</th><th scope="col">סכום</th><th scope="col">סטטוס</th><th scope="col"><span class="sr-only">פעולות</span></th></tr></thead><tbody>${bills.map(b=>`<tr><td><a href="#breakdown?bill=${b.id}" class="bill-name">${typeIcon(b.type)}<span><strong>${typeName(b.type)}</strong><small>${monthName(b.finish)}</small></span></a></td><td>${range(b)}</td><td>${money(b.amount_cents,true)}</td><td>${badge(b)}</td><td>${compact?`<a href="#breakdown?bill=${b.id}" class="text-button">פירוט</a>`:`<div class="actions"><a href="#breakdown?bill=${b.id}" class="icon-button" aria-label="פירוט חשבון ${typeName(b.type)} ${monthName(b.finish)}">${icon('pie')}</a><button class="icon-button" data-action="edit-bill" data-id="${b.id}" aria-label="עריכת חשבון ${typeName(b.type)} ${monthName(b.finish)}">${icon('edit')}</button><button class="icon-button delete" data-action="delete-bill" data-id="${b.id}" aria-label="מחיקת חשבון ${typeName(b.type)} ${monthName(b.finish)}">${icon('trash')}</button></div>`}</td></tr>`).join('')}</tbody></table></div>`;
}
function roommatesPage() {
  return pageHeader('האנשים שעושים את הבית.','שותפים, תקופות מגורים, וכל אחד עם המקום שלו.',addRoommateButton)+
    (!state.roommates.length?`<div class="panel">${empty('מי גר בבית?','הוסיפו שותף ראשון ואת תקופת המגורים שלו. אפשר להוסיף כמה תקופות לכל שותף.',addRoommateButton,'users')}</div>`:
    `<div class="roommates-grid">${state.roommates.map(r=>{const active=r.stays.some(s=>s.start<=state.today&&(!s.finish||s.finish>=state.today));const future=r.stays.every(s=>s.start>state.today);const debt=state.bills.flatMap(b=>b.allocations).filter(a=>a.roommate_id===r.id&&!a.paid_at).reduce((s,a)=>s+a.amount_cents,0);return `<article class="roommate-card"><div class="roommate-card-header"><span class="avatar ${r.color}">${esc(initials(r.name))}</span><div class="actions"><button class="icon-button" data-action="edit-roommate" data-id="${r.id}" aria-label="עריכת ${esc(r.name)}">${icon('edit')}</button><button class="icon-button delete" data-action="delete-roommate" data-id="${r.id}" aria-label="מחיקת ${esc(r.name)}">${icon('trash')}</button></div></div><h2>${esc(r.name)}</h2><div class="resident-status"><span class="badge ${active?'paid':'neutral'}">${active?'גר/ה בדירה':future?'מצטרפ/ת בקרוב':'תקופת מגורים הסתיימה'}</span></div>${r.stays.map(s=>`<div class="stay-item">${icon('calendar')}<div>${longDate(s.start)} – ${s.finish?longDate(s.finish):'ללא תאריך יציאה'}<strong>תקופת מגורים</strong></div></div>`).join('')}<div class="card-divider"></div><div class="roommate-card-bottom"><span>יתרה פתוחה בכל החשבונות</span>${money(debt,true)}</div></article>`;}).join('')}</div><div class="info-strip">${icon('info')}<span>יום הכניסה ויום היציאה נכללים בחישוב. יצאתם וחזרתם? אפשר להוסיף תקופת מגורים נוספת בעריכת השותף.</span></div>`);
}
function filteredBills() {
  return state.bills.filter(b=>(billKind==='all'||b.type===billKind)&&(!billSearch||`${typeName(b.type)} ${monthName(b.finish)} ${b.note} ${b.amount_cents/100}`.includes(billSearch)));
}
function billsPage() {
  return pageHeader('כל החשבונות, בלי בלגן.','מים וחשמל, עם חלוקה שמתעדכנת לפי מי שגר בדירה.',addBillButton)+`<div class="toolbar"><div class="segmented" role="group" aria-label="סוג החשבון">${[['all','כל החשבונות'],['electricity','חשמל'],['water','מים']].map(([key,label])=>`<button data-action="bill-filter" data-kind="${key}" class="${key===billKind?'selected':''}" aria-pressed="${key===billKind}">${label}</button>`).join('')}</div><label class="search-box">${icon('search')}<input type="search" id="bill-search" placeholder="חיפוש לפי חודש, הערה או סכום…" aria-label="חיפוש חשבונות" value="${esc(billSearch)}"></label></div><div class="panel" id="bills-results">${billTable(filteredBills(),'bills-table')}</div>`;
}
function breakdownPage(id) {
  if(!state.bills.length)return pageHeader('חלוקה ברורה. בית רגוע.','כל אחד רואה בדיוק כמה לשלם, ואיך הגענו לסכום.')+`<div class="panel">${empty('החלוקה מתחילה בחשבון הראשון','הוסיפו חשבון, ונציג כאן פירוט אישי לפי ימי המגורים.',addBillButton,'pie')}</div>`;
  const b=state.bills.find(b=>b.id===Number(id))||state.bills[0];
  const colors={sage:'#73977f',lavender:'#a299bd',peach:'#d7af96',blue:'#91b1c8',rose:'#c49aa9',sand:'#c0b587'};
  let angle=0;const stops=b.allocations.map(a=>{const start=angle;angle+=a.amount_cents/b.amount_cents*100;return `${colors[a.color]||colors.sage} ${start}% ${angle}%`;}).join(',');
  return pageHeader('חלוקה ברורה. בית רגוע.','כל אחד רואה בדיוק כמה לשלם, ואיך הגענו לסכום.',`<button class="button secondary" data-action="explain">${icon('info')}שיטת החישוב</button>`)+`
    <div class="breakdown-top"><select id="breakdown-bill" aria-label="בחירת חשבון לפירוט">${state.bills.map(item=>`<option value="${item.id}" ${item.id===b.id?'selected':''}>${typeName(item.type)} · ${monthName(item.finish)} · ${(item.amount_cents/100).toFixed(2)} ₪</option>`).join('')}</select>${badge(b)}</div>
    ${!b.allocations.length?`<div class="panel">${empty('החשבון ממתין לשותפים','אין כרגע תקופות מגורים שחופפות לחשבון. עדכנו את תקופות המגורים כדי לחשב חלוקה מחדש.',addRoommateButton,'users')}</div>`:`
    <div class="breakdown-grid"><section class="panel"><div class="bill-overview">${typeIcon(b.type)}<div><h2>חשבון ${typeName(b.type)}</h2><p>${range(b)}</p></div><strong class="bill-overview-amount">${money(b.amount_cents,true)}</strong></div>
    <div class="mini-metrics"><div><small>ימים בתקופת החשבון</small><strong>${Math.round((dateObj(b.finish)-dateObj(b.start))/86400000)+1} ימים</strong></div><div><small>ימי מגורים מצטברים</small><strong>${b.person_days} ימים</strong></div><div><small>עלות ליום מגורים (בקירוב)</small><strong>${money(Math.round(b.amount_cents/b.person_days))}</strong></div></div>
    ${b.locked?`<div class="locked-note">${icon('lock')} החלוקה נשמרה עם רישום התשלום הראשון. שינויים בשותפים לא משנים תשלומים שנרשמו.</div>`:''}
    ${b.allocations.map(a=>`<article class="allocation-row"><div class="allocation-top">${person(a)}${money(a.amount_cents)}</div><div class="allocation-details"><span>${a.days} ימי מגורים · ${(a.days/b.person_days*100).toFixed(1)}%</span><div class="progress-track"><div class="progress-fill" style="width:${a.days/b.person_days*100}%;background:${colors[a.color]}"></div></div>${paymentControl(a)}</div></article>`).join('')}
    ${b.note?`<div class="table-footer">${icon('info')}${esc(b.note)}</div>`:''}<div class="table-footer">${icon('shield')}סך החלוקה: ${money(sum(b.allocations,'amount_cents'))} · תואם בדיוק לסכום החשבון.</div></section>
    <aside class="breakdown-aside"><section class="panel donut-card"><div class="donut" style="background:conic-gradient(${stops})" role="img" aria-label="חלוקת החשבון: ${esc(b.allocations.map(a=>`${a.name}: ${(a.amount_cents/b.amount_cents*100).toFixed(1)} אחוזים`).join(', '))}"><div class="donut-inner"><span>סך הכול לחלוקה</span><strong>${money(b.amount_cents,true)}</strong><span>${b.allocations.length} שותפים</span></div></div><div class="donut-legend">${b.allocations.map(a=>`<div><span class="legend-item"><span class="swatch" style="background:${colors[a.color]}"></span>${esc(a.name)}</span><span>${(a.days/b.person_days*100).toFixed(1)}%</span></div>`).join('')}</div></section><section class="panel explanation"><h3>הוגן, גם כשלא כולם היו.</h3><p>כל יום מגורים נחשב. סופרים את הימים של כל שותף בתקופת החשבון, ומחלקים ביחס לסך ימי המגורים של כולם.</p><div class="formula">ימי המגורים שלך ÷ סך ימי המגורים<br>× סכום החשבון = החלק שלך</div><p>הסכומים מעוגלים לאגורות, והפרש העיגול מחולק כך שהסכום הכולל נשאר מדויק.</p></section></aside></div>`}`;
}
function paymentControl(allocation) {
  const paid = Boolean(allocation.paid_at);
  const label = paid ? `שולם · ${shortDate(allocation.paid_at)}` : 'סימון כשולם';
  const glyph = icon(paid ? 'circleCheck' : 'clock');
  if (publicDemo) {
    if (paid) return `<span class="payment-button is-paid">${glyph}${label}</span>`;
    return '<span class="badge unpaid">ממתין לתשלום</span>';
  }
  const action = paid ? 'ביטול תשלום של' : 'סימון תשלום עבור';
  return `<button class="payment-button ${paid ? 'is-paid' : ''}" data-action="payment" data-id="${allocation.id}" data-paid="${paid}" aria-pressed="${paid}" aria-label="${action} ${esc(allocation.name)}">${glyph}${label}</button>`;
}
function historyBills() {
  return state.bills.filter(b=>(historyFilters.type==='all'||b.type===historyFilters.type)&&(historyFilters.status==='all'||b.status===historyFilters.status)&&(!historyFilters.from||b.finish>=historyFilters.from)&&(!historyFilters.to||b.start<=historyFilters.to));
}
function historyResults() {
  const bills=historyBills();const total=sum(bills,'amount_cents'),paid=sum(bills,'paid_cents');
  return `<div class="history-summary">${stat('סך החשבונות בסינון',money(total,true),`${bills.length} חשבונות`,'receipt')}${stat('תשלומים שנרשמו',money(paid,true),'לפי סימוני התשלום','circleCheck',true)}${stat('יתרה פתוחה',money(total-paid,true),'בחשבונות המוצגים','wallet')}</div><div class="panel">${bills.length?billTable(bills,'history-table'):empty('אין חשבונות שמתאימים לסינון','נסו לבחור תקופה רחבה יותר או להסיר את הסינון.',`<button class="button secondary" data-action="reset-history">איפוס הסינון</button>`,'history')}</div>`;
}
function historyPage() {
  return pageHeader('כל מה שהיה בבית.','היסטוריית החשבונות והתשלומים, מסודרת ונגישה.')+`<div class="filter-panel"><label>סוג חשבון<select data-history="type">${[['all','כל הסוגים'],['electricity','חשמל'],['water','מים']].map(([v,t])=>`<option value="${v}" ${historyFilters.type===v?'selected':''}>${t}</option>`).join('')}</select></label><label>סטטוס<select data-history="status">${[['all','כל הסטטוסים'],...Object.entries(statusNames)].map(([v,t])=>`<option value="${v}" ${historyFilters.status===v?'selected':''}>${t}</option>`).join('')}</select></label><label>מתאריך<input class="field-control" type="date" data-history="from" value="${historyFilters.from}"></label><label>עד תאריך<input class="field-control" type="date" data-history="to" value="${historyFilters.to}"></label><button class="text-button" data-action="reset-history">איפוס סינון</button></div><div id="history-results">${historyResults()}</div>`;
}
function modalHeader(title,subtitle='') {return `<div class="modal-header"><div><h2 id="modal-title">${title}</h2>${subtitle?`<p>${subtitle}</p>`:''}</div><button class="icon-button" data-action="close-modal" aria-label="סגירת החלון">${icon('close')}</button></div>`;}
function openModal(html) {document.querySelector('#modal-content').innerHTML=html;modal.showModal();}
function formFooter(label='שמירת השינויים') {return `<div class="modal-footer"><button type="button" class="button secondary" data-action="close-modal">ביטול</button><button type="submit" class="button primary">${label}</button></div>`;}
function stayFields(stay={start:state.today,finish:''},index=1) {
  return `<div class="stay-fields"><div class="stay-fields-top"><span>תקופת מגורים</span><button type="button" class="icon-button delete" data-action="remove-stay" aria-label="הסרת תקופת מגורים">${icon('close')}</button></div><div class="field-row"><div class="field"><label for="stay-start-${index}">תאריך כניסה</label><input class="field-control stay-start" id="stay-start-${index}" type="date" value="${esc(stay.start)}" required></div><div class="field"><label for="stay-finish-${index}">תאריך יציאה <small>(לא חובה)</small></label><input class="field-control stay-finish" id="stay-finish-${index}" type="date" value="${esc(stay.finish||'')}"></div></div></div>`;
}
let stayIndex=1;
function roommateModal(id) {
  const r=state.roommates.find(r=>r.id===id);
  stayIndex=(r?.stays.length||1)+1;
  const colorLabels={sage:'ירוק',lavender:'סגול',peach:'אפרסק',blue:'כחול',rose:'ורוד',sand:'חול'};
  openModal(`${modalHeader(r?'עריכת שותף':'נעים להכיר, שותף חדש.', 'מוסיפים פרטים קטנים. עושים סדר גדול.')}<form id="roommate-form" data-id="${id||''}"><div class="modal-body"><div class="field"><label for="roommate-name">שם מלא</label><input class="field-control" name="name" id="roommate-name" placeholder="איך קוראים לשותף?" maxlength="60" value="${esc(r?.name||'')}" required autocomplete="name"></div><div class="field"><span>צבע אישי</span><div class="colors" role="group" aria-label="בחירת צבע אישי">${Object.entries(colorLabels).map(([c,label])=>`<label class="color-choice"><input type="radio" name="color" value="${c}" ${c===(r?.color||'sage')?'checked':''} aria-label="${label}"><span style="background:var(--${c})"></span></label>`).join('')}</div></div><div id="stays-fields">${(r?.stays||[{start:state.today,finish:''}]).map((s,i)=>stayFields(s,i+1)).join('')}</div><button type="button" class="text-button" data-action="add-stay">${icon('plus')}תקופת מגורים נוספת</button><div class="modal-info">יום הכניסה ויום היציאה נכללים בחישוב. ללא תאריך יציאה, השותף נחשב כדייר עד סוף תקופת החשבון. שינוי יעדכן חשבונות פתוחים; חשבונות עם תשלום רשום שומרים על החלוקה שלהם.</div><div class="form-error" role="alert"></div></div>${formFooter(r?'שמירת השינויים':'הוספת השותף')}</form>`);
}
function billModal(id) {
  const b=state.bills.find(b=>b.id===id);
  if(b?.locked){toast('יש לבטל את סימוני התשלום בחלוקה לפני עריכת החשבון.',true);return;}
  const start=state.today.slice(0,8)+'01';
  openModal(`${modalHeader(b?'עריכת חשבון':'חשבון חדש. חלוקה פשוטה.', 'מזינים את הפרטים, והחישוב כבר עלינו.')}<form id="bill-form" data-id="${id||''}"><div class="modal-body"><div class="field-row"><div class="field"><label for="bill-type">סוג חשבון</label><select id="bill-type" name="type"><option value="electricity" ${b?.type==='electricity'?'selected':''}>חשמל</option><option value="water" ${b?.type==='water'?'selected':''}>מים</option></select></div><div class="field"><label for="bill-amount">סכום החשבון (₪)</label><input id="bill-amount" class="field-control" type="number" name="amount" min="0.01" max="10000000" step="0.01" placeholder="0.00" value="${b?(b.amount_cents/100).toFixed(2):''}" required inputmode="decimal"></div></div><div class="field-row"><div class="field"><label for="bill-start">תחילת תקופת החשבון</label><input id="bill-start" class="field-control" type="date" name="start" value="${b?.start||start}" required></div><div class="field"><label for="bill-finish">סיום תקופת החשבון</label><input id="bill-finish" class="field-control" type="date" name="finish" value="${b?.finish||state.today}" required></div></div><div class="field"><label for="bill-note">הערה <small>(לא חובה)</small></label><textarea id="bill-note" class="field-control" name="note" maxlength="500" placeholder="למשל, מספר החשבונית או הערה לשותפים">${esc(b?.note||'')}</textarea></div><div class="modal-info">${icon('shield')}החשבון יחולק לפי ימי המגורים של השותפים בתקופה שבחרתם. הסכום הכולל יישאר מדויק עד האגורה.</div><div class="form-error" role="alert"></div></div>${formFooter(b?'שמירת השינויים':'הוספה וחישוב החלוקה')}</form>`);
}
function explainModal() {
  openModal(`${modalHeader('כל יום נחשב.','שיטת החלוקה, בשקיפות מלאה.')}<div class="modal-body explain-content"><p>החלוקה מבוססת על האלגוריתם המקורי: כל שותף משתתף בחשבון לפי מספר הימים שבהם גר בדירה במהלך תקופת החשבון.</p><div class="formula">סכום החשבון × ימי המגורים של השותף<br>÷ סך ימי המגורים של כולם</div><h3>דוגמה קטנה</h3><p>בחשבון של 600 ₪, נועה גרה 30 ימים ואיתי גר 20 ימים. יחד נצברו 50 ימי מגורים. נועה תשלם 360 ₪ ואיתי ישלם 240 ₪.</p><h3>הפרטים שעושים את ההבדל</h3><p>יום הכניסה ויום היציאה נכללים. נספרים רק ימים בתוך תקופת החשבון. ימים שבהם הדירה הייתה ריקה אינם מוסיפים ימי מגורים; מלוא החשבון מחולק בין השותפים בהתאם למשקל הימים שלהם.</p><h3>עד האגורה האחרונה</h3><p>החלוקה מחושבת במדויק. אגורות שנותרו לאחר עיגול מחולקות לפי השארית הגדולה ביותר, ובשוויון לפי סדר הוספת השותפים.</p><h3>מה קורה אחרי תשלום?</h3><p>סימון תשלום שומר את החלוקה כצילום מצב. שינוי שותפים מעדכן רק חשבונות ללא תשלומים רשומים. ביטול כל סימוני התשלום פותח את החשבון ומחשב אותו שוב לפי תקופות המגורים העדכניות.</p></div><div class="modal-footer"><button class="button primary" data-action="close-modal">הבנתי, אפשר להמשיך</button></div>`);
}
function confirmDelete(kind,id) {
  const item=(kind==='roommates'?state.roommates:state.bills).find(i=>i.id===id);
  if(!item)return;
  if(kind==='bills'&&item.locked){toast('יש לבטל את סימוני התשלום לפני מחיקת החשבון.',true);return;}
  const label=kind==='roommates'?item.name:`חשבון ${typeName(item.type)} של ${monthName(item.finish)}`;
  openModal(`${modalHeader('למחוק את '+esc(label)+'?')}<form id="delete-form" data-kind="${kind}" data-id="${id}"><div class="modal-body"><p class="confirm-copy">${kind==='roommates'?'השותף ותקופות המגורים יימחקו. חשבונות פתוחים יחושבו מחדש, והיסטוריה עם תשלומים רשומים תישמר. אם לא יישארו דיירים בתקופת חשבון, הוא יסומן כממתין לחלוקה.':'החשבון והחלוקה שלו יימחקו מהדירה.'} הפעולה אינה ניתנת לביטול.</p><div class="form-error" role="alert"></div></div><div class="modal-footer"><button type="button" class="button secondary" data-action="close-modal">חזרה</button><button type="submit" class="button danger">כן, למחוק</button></div></form>`);
}
function toast(message,error=false) {
  clearTimeout(toastTimer);document.querySelector('#toast-region').innerHTML=`<div class="toast ${error?'error':''}">${icon(error?'info':'circleCheck')}<span>${esc(message)}</span></div>`;
  toastTimer=setTimeout(()=>document.querySelector('#toast-region').replaceChildren(),6000);
}
async function mutation(work,message,after) {
  if(busy)return;busy=true;
  document.querySelectorAll('#modal button, #main .payment-button').forEach(b=>b.disabled=true);
  try{const result=await work();if(modal.open)modal.close();await load();if(after)after(result);toast(message);}
  catch(error){const field=modal.open?modal.querySelector('.form-error'):null;if(field)field.textContent=error.message;else toast(error.message,true);}
  finally{busy=false;document.querySelectorAll('#modal button, #main .payment-button').forEach(b=>b.disabled=false);}
}
document.addEventListener('click',event=>{
  const button=event.target.closest('[data-action]');if(!button||button.disabled)return;
  const action=button.dataset.action,id=Number(button.dataset.id);
  if(action==='close-modal'){if(!busy)modal.close();}
  else if(action==='add-roommate')roommateModal();
  else if(action==='edit-roommate')roommateModal(id);
  else if(action==='add-bill'){if(!state.roommates.length){toast('קודם מוסיפים לפחות שותף אחד ואת תקופת המגורים שלו.');roommateModal();}else billModal();}
  else if(action==='edit-bill')billModal(id);
  else if(action==='delete-roommate')confirmDelete('roommates',id);
  else if(action==='delete-bill')confirmDelete('bills',id);
  else if(action==='explain')explainModal();
  else if(action==='add-stay'){if(modal.querySelectorAll('.stay-fields').length>=30)return;document.querySelector('#stays-fields').insertAdjacentHTML('beforeend',stayFields({start:state.today,finish:''},stayIndex++));}
  else if(action==='remove-stay'){if(modal.querySelectorAll('.stay-fields').length>1)button.closest('.stay-fields').remove();else toast('יש להשאיר לפחות תקופת מגורים אחת.');}
  else if(action==='payment')mutation(()=>api(`/allocations/${id}`,'PATCH',{paid:button.dataset.paid!=='true'}),button.dataset.paid==='true'?'סימון התשלום בוטל.':'התשלום נרשם. עוד דבר קטן שסגרנו.');
  else if(action==='bill-filter'){billKind=button.dataset.kind;render();}
  else if(action==='reset-history'){historyFilters={type:'all',status:'all',from:'',to:''};render();}
  else if(action==='demo')mutation(()=>api('/demo','POST',{}),'הדירה לדוגמה מוכנה. כל הנתונים כאן להמחשה.');
});
document.addEventListener('change',event=>{
  if(event.target.id==='dashboard-month'){selectedMonth=event.target.value;render();}
  if(event.target.id==='breakdown-bill')navigate('breakdown',event.target.value);
  if(event.target.dataset.history){historyFilters[event.target.dataset.history]=event.target.value;const from=document.querySelector('[data-history=from]'),to=document.querySelector('[data-history=to]');to.min=from.value;from.max=to.value;document.querySelector('#history-results').innerHTML=historyResults();}
});
document.addEventListener('input',event=>{if(event.target.id==='bill-search'){billSearch=event.target.value.trim();document.querySelector('#bills-results').innerHTML=billTable(filteredBills(),'bills-table');}});
document.addEventListener('submit',event=>{
  const form=event.target;if(!['roommate-form','bill-form','delete-form'].includes(form.id))return;event.preventDefault();
  const id=form.dataset.id,data=Object.fromEntries(new FormData(form));
  if(form.id==='roommate-form'){data.stays=[...form.querySelectorAll('.stay-fields')].map(el=>({start:el.querySelector('.stay-start').value,finish:el.querySelector('.stay-finish').value||null}));mutation(()=>api(`/roommates${id?'/'+id:''}`,id?'PUT':'POST',data),id?'פרטי השותף עודכנו.':'השותף נוסף לבית.');}
  if(form.id==='bill-form')mutation(()=>api(`/bills${id?'/'+id:''}`,id?'PUT':'POST',data),id?'החשבון עודכן והחלוקה חושבה מחדש.':'החשבון נוסף. לכל שותף יש עכשיו את החלק שלו.',result=>navigate('breakdown',result.id));
  if(form.id==='delete-form')mutation(()=>api(`/${form.dataset.kind}/${id}`,'DELETE'),'הרשומה נמחקה והנתונים עודכנו.');
});
modal.addEventListener('cancel',event=>{if(busy)event.preventDefault();});
modal.addEventListener('click',event=>{if(event.target===modal&&!busy){const rect=modal.getBoundingClientRect();if(event.clientX<rect.left||event.clientX>rect.right||event.clientY<rect.top||event.clientY>rect.bottom)modal.close();}});
window.addEventListener('hashchange',()=>{render();main.scrollIntoView({block:'start'});});
load().catch(error=>{main.innerHTML=`<div class="panel">${empty('לא הצלחנו להתחבר לבית',esc(error.message),'<button class="button primary" data-action="retry">ניסיון נוסף</button>','info')}</div>`;document.querySelector('[data-action=retry]').addEventListener('click',()=>location.reload());});
