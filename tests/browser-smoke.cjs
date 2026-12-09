/* Isolated application QA: creates its own browser and temporary demo database.
   Never attaches to an existing browser or reads a user's profile. */
const {chromium} = require(process.env.PLAYWRIGHT_MODULE || 'playwright');
const {spawn} = require('node:child_process');
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const root = path.resolve(__dirname, '..');
const venvPython = path.join(root, '.venv', process.platform === 'win32' ? 'Scripts/python.exe' : 'bin/python');
const python = process.env.PYTHON_BIN || (fs.existsSync(venvPython) ? venvPython : 'python');
const port = process.env.BAYIT_TEST_PORT || '5052';
const base = `http://127.0.0.1:${port}`;
const screenshots = path.join(root, 'docs', 'screenshots');
const serverCode = `import tempfile\nfrom pathlib import Path\nfrom bayit import create_app\nwith tempfile.TemporaryDirectory(prefix='bayit-browser-') as tmp:\n app=create_app({'DATABASE':str(Path(tmp)/'qa.sqlite3'),'DEMO':True,'SECRET_KEY':'browser-qa-only'})\n app.run(host='127.0.0.1',port=${Number(port)},debug=False)\n`;
let browser;
const server = spawn(python, ['-c',serverCode], {cwd:root,stdio:['ignore','pipe','pipe'],windowsHide:true});
let serverOutput='';
server.stderr.on('data',chunk=>serverOutput+=chunk);
server.on('error',error=>serverOutput+=error.message);

(async()=>{
  try {
    let ready=false;
    for(let attempt=0;attempt<60;attempt++){
      if(server.exitCode!==null)throw new Error(serverOutput);
      try{const response=await fetch(base);if(response.ok){ready=true;break;}}catch{}
      await new Promise(resolve=>setTimeout(resolve,250));
    }
    if(!ready)throw new Error('QA server did not start: '+serverOutput);
    const chromePath=process.env.CHROME_PATH || (process.platform==='win32'?'C:/Program Files/Google/Chrome/Application/chrome.exe':undefined);
    browser=await chromium.launch({headless:true,...(chromePath?{executablePath:chromePath}:{})});
    const context=await browser.newContext({viewport:{width:1440,height:1100},deviceScaleFactor:1,locale:'he-IL'});
    const page=await context.newPage();
    const errors=[];page.on('pageerror',error=>errors.push(error.message));
    fs.mkdirSync(screenshots,{recursive:true});
    await page.goto(base);
    await page.getByRole('heading',{name:'קצת סדר, הרבה שקט.'}).waitFor();
    await page.evaluate(()=>document.fonts.ready);
    assert.equal(await page.locator('.balance-card').count(),4);
    assert.equal(await page.locator('html').getAttribute('dir'),'rtl');
    await page.screenshot({path:path.join(screenshots,'dashboard-desktop.png'),fullPage:true});
    console.log('PASS desktop dashboard and Hebrew RTL');

    // A second browser context verifies independent sessions and mobile layouts.
    const screenshotContext=await browser.newContext({viewport:{width:1440,height:1100},locale:'he-IL'});
    const demo=await screenshotContext.newPage();
    demo.on('pageerror',error=>errors.push(error.message));
    await demo.goto(base+'/#breakdown');
    await demo.getByRole('heading',{name:'חלוקה ברורה. בית רגוע.'}).waitFor();
    await demo.evaluate(()=>Promise.all(document.getAnimations().map(a=>a.finished.catch(()=>{}))));
    await demo.screenshot({path:path.join(screenshots,'breakdown-desktop.png'),fullPage:true});
    await demo.setViewportSize({width:390,height:844});
    for(const [route,title] of [['dashboard','קצת סדר, הרבה שקט.'],['roommates','האנשים שעושים את הבית.'],['bills','כל החשבונות, בלי בלגן.'],['breakdown','חלוקה ברורה. בית רגוע.'],['history','כל מה שהיה בבית.']]){
      await demo.goto(base+'/#'+route);
      await demo.getByRole('heading',{name:title}).waitFor();
      await demo.evaluate(()=>Promise.all(document.getAnimations().map(a=>a.finished.catch(()=>{}))));
      const size=await demo.evaluate(()=>({width:innerWidth,scroll:document.documentElement.scrollWidth}));
      if(size.scroll>size.width){
        await demo.screenshot({path:path.join(screenshots,route+'-overflow.png'),fullPage:true});
        console.log(await demo.evaluate(()=>[...document.querySelectorAll('body *')].map(el=>({tag:el.tagName,class:el.className,x:el.getBoundingClientRect().x,w:el.getBoundingClientRect().width})).filter(e=>e.w>innerWidth||e.x<0).slice(0,30)));
      }
      assert.ok(size.scroll<=size.width,`Horizontal document overflow on ${route}: ${JSON.stringify(size)}`);
      await demo.screenshot({path:path.join(screenshots,route+'-mobile.png'),fullPage:false});
    }
    await demo.goto(base+'/#roommates');
    await demo.getByRole('button',{name:'הוספת שותף',exact:true}).first().click();
    await demo.getByRole('dialog').waitFor();
    await demo.evaluate(()=>Promise.all(document.getAnimations().map(a=>a.finished.catch(()=>{}))));
    await demo.screenshot({path:path.join(screenshots,'roommate-modal-mobile.png'),fullPage:false});
    await demo.keyboard.press('Escape');
    assert.equal(await demo.getByRole('dialog').count(),0);

    await page.locator('[data-page=roommates]').click();
    await page.getByRole('heading',{name:'האנשים שעושים את הבית.'}).waitFor();
    assert.equal(await page.locator('.roommate-card').count(),4);
    await page.getByRole('button',{name:'הוספת שותף',exact:true}).first().click();
    await page.getByLabel('שם מלא').fill('שותף בדיקה');
    await page.getByLabel('תאריך כניסה',{exact:true}).fill('2026-01-01');
    await page.getByRole('button',{name:'תקופת מגורים נוספת'}).click();
    assert.equal(await page.locator('.stay-fields').count(),2);
    await page.getByRole('button',{name:'הסרת תקופת מגורים'}).last().click();
    await page.getByRole('button',{name:'הוספת השותף',exact:true}).click();
    await page.getByRole('heading',{name:'שותף בדיקה',exact:true}).waitFor();
    await page.getByRole('button',{name:'עריכת שותף בדיקה',exact:true}).click();
    await page.getByLabel('שם מלא').fill('שותף מעודכן');
    await page.getByRole('button',{name:'שמירת השינויים',exact:true}).click();
    await page.getByRole('heading',{name:'שותף מעודכן',exact:true}).waitFor();
    console.log('PASS roommate creation, multiple-stay editor and update');

    await page.getByRole('link',{name:'החשבונות',exact:true}).click();
    await page.getByRole('heading',{name:'כל החשבונות, בלי בלגן.'}).waitFor();
    await page.getByRole('button',{name:'מים',exact:true}).click();
    assert.equal(await page.locator('tbody tr').count(),6);
    await page.getByRole('searchbox').fill('אין חשבון כזה');
    await page.getByRole('heading',{name:'אין כאן חשבונות עדיין'}).waitFor();
    await page.getByRole('searchbox').fill('');
    await page.getByRole('button',{name:'חשבון חדש',exact:true}).click();
    await page.getByLabel('סכום החשבון (₪)').fill('100.01');
    await page.getByLabel('תחילת תקופת החשבון').fill('2026-01-01');
    await page.getByLabel('סיום תקופת החשבון').fill('2026-01-30');
    await page.getByRole('button',{name:'הוספה וחישוב החלוקה'}).click();
    await page.getByRole('heading',{name:'חלוקה ברורה. בית רגוע.'}).waitFor();
    assert.ok((await page.locator('.allocation-row').count())>=1);
    await page.getByRole('button',{name:/סימון תשלום עבור/}).first().click();
    await page.locator('.payment-button.is-paid').first().waitFor();
    await page.getByRole('button',{name:/ביטול תשלום של/}).first().click();
    await page.locator('.payment-button:not(.is-paid)').first().waitFor();
    console.log('PASS bill filter, search, creation and payment toggle');

    await page.getByRole('link',{name:'היסטוריה',exact:true}).click();
    await page.getByRole('heading',{name:'כל מה שהיה בבית.'}).waitFor();
    await page.locator('[data-history=type]').selectOption('water');
    assert.equal(await page.locator('tbody tr').count(),6);
    await page.locator('[data-history=from]').fill('2099-01-01');
    await page.getByRole('heading',{name:'אין חשבונות שמתאימים לסינון'}).waitFor();
    await page.getByRole('button',{name:'איפוס הסינון',exact:true}).click();
    assert.equal(await page.locator('tbody tr').count(),13);
    console.log('PASS history type/date filtering and reset');

    assert.deepEqual(errors,[]);
    console.log('PASS five mobile layouts (390px), modal, Escape and no JavaScript errors');
    console.log('Browser checks complete. Screenshots: docs/screenshots/');
  } finally {
    if(browser)await browser.close();
    server.kill();
  }
})().catch(error=>{console.error(error);process.exitCode=1;});
