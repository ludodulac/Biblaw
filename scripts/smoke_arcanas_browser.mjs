import assert from 'node:assert/strict';
import { createRequire } from 'node:module';
const { chromium, devices } = createRequire(import.meta.url)('playwright');
const base = process.env.BIBLAW_SMOKE_URL || 'http://127.0.0.1:8761/';
const browser = await chromium.launch({executablePath:process.env.CHROMIUM || undefined});
const known = [246,247,248,249,250,251,252,253,254,255,257,258,259,260,261,262,263,264,265,266,267,268];
try {
  for (const [width,height] of [[320,568],[393,720],[720,393],[1366,768]]) {
    const mobile = width !== 1366;
    const context = await browser.newContext({ ...(mobile ? devices['Pixel 7'] : {}), viewport:{width,height} });
    // External playback is separately checked against YouTube. Keep the
    // renderer tests deterministic and separate from any third-party outage.
    await context.route('https://www.youtube-nocookie.com/**',r=>r.fulfill({body:'<!doctype html><title>YouTube test stand-in</title>'}));
    const page = await context.newPage();
    const errors = [];
    page.on('pageerror',e=>errors.push(String(e)));
    await page.goto(base,{waitUntil:'domcontentloaded'});
    await page.getByRole('link',{name:'Les 22 Arcanas'}).click();
    await page.waitForURL(/arcanas\.html/);
    const buttons=page.locator('#nav button');
    assert.equal(await buttons.count(),23);
    const geometry=await buttons.evaluateAll(buttons=>buttons.map(b=>{
      const r=b.getBoundingClientRect();
      return {x:r.x,y:r.y,right:r.right,bottom:r.bottom,width:r.width,height:r.height};
    }));
    assert.equal(new Set(geometry.map(r=>r.y)).size,3);
    const viewport = await page.evaluate(()=>({w:innerWidth,h:innerHeight,scrollW:document.documentElement.scrollWidth}));
    assert.equal(viewport.w,viewport.scrollW);
    assert.ok(geometry.every(r=>r.x>=0&&r.right<=viewport.w&&r.y>=0&&r.bottom<=viewport.h&&r.width>=24&&r.height>=(height>450?44:32)));
    assert.equal(await page.locator('#details').isVisible(),false);
    const ids = new Set();
    const refs = [];
    for(let i=0;i<23;i++){
      await buttons.nth(i)[mobile?'tap':'click']();
      assert.equal(await buttons.nth(i).getAttribute('aria-pressed'),'true');
      assert.equal(await page.locator('#nav button[aria-pressed=true]').count(),1);
      const v=new URL(await page.locator('#video').getAttribute('src'));
      const id=v.pathname.slice('/embed/'.length);
      assert.match(id,/^[\w-]{11}$/);assert.equal(v.hostname,'www.youtube-nocookie.com');
      assert.equal(await page.locator('#external').getAttribute('href'),'https://youtu.be/'+id);
      ids.add(id);
      const expected=i?[['38',known[i-1]]]:[['18',114],['22',157]];
      const links=page.locator('#psalm a');
      assert.equal(await links.count(),expected.length);
      for(const [j,[book,num]] of expected.entries()){
        const href=await links.nth(j).getAttribute('href');
        assert.equal(href,'index.html?psaume=book-'+book+'-psalm-'+num);
        refs.push({i,j,num,href});
      }
      if(i){
        assert.equal(await page.locator('#details').isVisible(),true);
        assert.ok((await page.locator('#movement').textContent()).trim().length>20);
        assert.ok((await page.locator('#mantra').textContent()).trim().length>20);
        assert.match(page.url(),new RegExp('#commandement-'+i+'$'));
      }
    }
    assert.equal(ids.size,23);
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
    if(process.env.BIBLAW_SCREENSHOT && width===393) await page.screenshot({path:process.env.BIBLAW_SCREENSHOT});
    assert.deepEqual(errors,[]);
    console.log(`${width}×${height}: 23 boutons/vidéos, 3 lignes, 24 liens`);
    await context.close();
  }
} finally { await browser.close(); }
