import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
import { readFile } from 'node:fs/promises';
const { chromium, devices } = createRequire(import.meta.url)('playwright');
const base = process.env.BIBLAW_SMOKE_URL || 'http://127.0.0.1:8761/';
const browser = await chromium.launch({executablePath:process.env.CHROMIUM || undefined});
const known = [246,247,248,249,250,251,252,253,254,255,257,258,259,260,261,262,263,264,265,266,267,268];
try {
  for (const [width,height] of [[320,568],[393,720],[720,393],[1366,768]]) {
    const mobile = width !== 1366;
    const context = await browser.newContext({ ...(mobile ? devices['Pixel 7'] : {}), viewport:{width,height} });
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror',e=>errors.push(String(e)));
    await page.goto(base,{waitUntil:'domcontentloaded'});
    const entry = page.getByRole('link',{name:'Les 22 Arcanas'});
    assert.equal(await entry.count(), 1);
    assert.ok(await entry.evaluate(a => a.parentElement.matches('footer') && a.nextElementSibling?.id === 'donateDetails' && a.nextElementSibling === a.parentElement.lastElementChild));
    await entry.click();
    await page.waitForURL(/arcanas\.html/);
    const buttons=page.locator('#nav button');
    assert.equal(await buttons.count(),23);
    const geometry=await buttons.evaluateAll(buttons=>buttons.map(b=>{
      const r=b.getBoundingClientRect();
      return {x:r.x,y:r.y,right:r.right,bottom:r.bottom,width:r.width,height:r.height};
    }));
    assert.equal(new Set(geometry.map(r=>r.y)).size,5);
    assert.deepEqual(await page.locator('#nav .line').evaluateAll(rows =>
      rows.map(row => Array.from(row.querySelectorAll('button'), b => b.textContent))), [
      ['Intro'], ['1er','2e','3e','4e','5e','6e','7e'], ['8e','9e','10e','11e','12e','13e','14e'],
      ['15e','16e','17e','18e','19e','20e','21e'], ['22e'],
    ]);
    const rainbow = ['rgb(199, 46, 56)','rgb(220, 106, 32)','rgb(182, 138, 4)','rgb(49, 128, 77)','rgb(40, 120, 180)','rgb(75, 74, 160)','rgb(132, 62, 176)'];
    assert.equal(await buttons.first().evaluate(b => getComputedStyle(b,'::before').content), 'none');
    const circles = await buttons.evaluateAll(list => list.slice(1).map(b => {
      const ring = getComputedStyle(b,'::before');
      return {color:ring.borderTopColor,shape:ring.borderTopLeftRadius,ratio:ring.aspectRatio,
        width:parseFloat(ring.width),height:parseFloat(ring.height),fill:ring.backgroundColor};
    }));
    assert.deepEqual(circles.map(c=>c.color), [...rainbow,...rainbow,...rainbow,'rgb(255, 255, 255)']);
    assert.ok(circles.every(c=>c.shape==='50%'&&c.ratio==='1 / 1'&&c.width===c.height&&c.width>=28&&c.fill==='rgb(255, 255, 255)'));
    const viewport = await page.evaluate(()=>({w:innerWidth,h:innerHeight,scrollW:document.documentElement.scrollWidth}));
    assert.equal(viewport.w,viewport.scrollW);
    assert.ok(geometry.every(r=>r.x>=0&&r.right<=viewport.w&&r.y>=0&&r.bottom<=viewport.h&&r.width>=24&&r.height>=(height>450?44:32)));
    assert.equal(await page.locator('#details').isVisible(),false);
    assert.equal(await page.getByRole('link',{name:/YouTube/i}).count(),0);
    assert.ok(await page.locator('#nav').evaluate(nav => nav.previousElementSibling.id === 'psalm' && getComputedStyle(nav).position === 'sticky'));
    const images = new Set();
    assert.equal(await page.locator('iframe').count(),0);
    const refs = [];
    for(let i=0;i<23;i++){
      await buttons.nth(i)[mobile?'tap':'click']();
      assert.equal(await buttons.nth(i).getAttribute('aria-pressed'),'true');
      assert.equal(await page.locator('#nav button[aria-pressed=true]').count(),1);
      const cards = page.locator('#arcana-carousel article');
      const count = await cards.count();
      assert.ok(i ? count >= 4 : count === 5);
      assert.equal(await page.locator('#arcana-count').textContent(), `1 / ${count}`);
      assert.ok(await cards.evaluateAll(items => items.every(card => card.querySelector('p')?.textContent.trim())));
      assert.ok(await page.locator('#heading').evaluate(h => h.nextElementSibling?.contains(document.getElementById('arcana-carousel')) && !!h.nextElementSibling?.nextElementSibling?.querySelector('#mantra')));
      const labels = await cards.locator('.arcana-label').allTextContents();
      assert.ok(await cards.evaluateAll(items => items.every(card => card.firstElementChild?.matches('.arcana-label') && !card.innerText.match(/\\bp\\. \\d+/))));
      if(i) {
        assert.ok((await page.locator('#heading').textContent()).startsWith(i + '. '));
        assert.deepEqual(labels.slice(0,2),['Premier mouvement','Deuxième mouvement']);
        if(i===1) assert.equal(await page.locator('#heading').textContent(),'1. Tu ne tueras pas la vie.');
      } else {
        assert.deepEqual(labels,Array(5).fill('Introduction'));
      }
      const art = cards.locator('img');
      if (i) {
        const paths = await art.evaluateAll(img => img.map(x=>x.getAttribute('src')));
        assert.equal(paths.length, i === 2 ? count - 1 : count - (await cards.locator('.arcana-label').allTextContents()).filter(x => x === 'Répétition').length);
        await art.evaluateAll(img => Promise.all(img.map(el => {el.loading = 'eager'; return el.decode();})));
        paths.forEach(href=>images.add(href));
      } else {
        assert.equal(await art.count(),0);
      }
      if(i===2) {
        await page.locator('#arcana-next').click();
        await page.waitForFunction(() => document.getElementById('arcana-count').textContent === '2 / 4');
        assert.equal(await cards.nth(1).locator('img').count(),0);
        await page.locator('#arcana-prev').click();
      }
      const expected=i?[['38',known[i-1]]]:[['18',114],['22',157]];
      const links=page.locator('#psalm a');
      assert.equal(await links.count(),expected.length);
      for(const [j,[book,num]] of expected.entries()){
        const href=await links.nth(j).getAttribute('href');
        assert.equal(href,'index.html?psaume=book-'+book+'-psalm-'+num);
        const file = 'book-'+book.padStart(2,'0')+'/psalm-'+String(num).padStart(3,'0')+'.json';
        const source = JSON.parse(await readFile(new URL('../data/corpus/books/'+file,import.meta.url),'utf8'));
        assert.equal(await links.nth(j).innerText(), 'Gabriel · Psaume '+num+' : '+source.title.replace('L’A rchange','l’Archange').replace(/ ’/g,'’'));
        refs.push({i,j,num,href});
      }
      if(i){
        assert.equal(await page.locator('#details').isVisible(),true);
        assert.ok((await page.locator('#mantra').textContent()).trim().length>20);
        assert.match(page.url(),new RegExp('#commandement-'+i+'$'));
      }
    }
    assert.equal(images.size,155);
    await page.reload({waitUntil:'domcontentloaded'});
    assert.equal(await buttons.nth(22).getAttribute('aria-pressed'),'true');
    if(width===393){
      // Follow each actual link and assert the live corpus dialog, not just
      // HTTP status or presence of a URL in source.
      for(const {i,j,num} of refs){
        await buttons.nth(i).tap();
        await page.locator('#psalm a').nth(j).tap();
        await page.locator('#recordDialog[open]').waitFor({timeout:15000});
        assert.match(await page.locator('#dialogEyebrow').innerText(),new RegExp('Psaume\\s+'+num+'\\b','i'));
        assert.ok((await page.locator('#dialogContent').innerText()).trim().length>50);
        await page.goBack({waitUntil:'domcontentloaded'});
        assert.equal(await buttons.nth(i).getAttribute('aria-pressed'),'true');
      }
    }
    await buttons.first()[mobile?'tap':'click']();
    // At the end of scroll, including landscape, there must never be a
    // blank spacer between the last link and the nav.
    const spacing = await page.locator('#content').evaluate(main => {
      main.scrollTop = main.scrollHeight;
      return document.querySelector('#nav').getBoundingClientRect().top -
        document.querySelector('#psalm a:last-child').getBoundingClientRect().bottom;
    });
    assert.ok(Math.abs(spacing) <= 8,'Last link and nav gap: '+spacing);
    if(process.env.BIBLAW_SCREENSHOT && width===393) await page.screenshot({path:process.env.BIBLAW_SCREENSHOT});
    assert.deepEqual(errors,[]);
    console.log(`${width}×${height}: 23 boutons, carrousel et, 5 lignes (Intro, 3×7, puis 22), 24 liens`);
    await context.close();
  }
} finally { await browser.close(); }
