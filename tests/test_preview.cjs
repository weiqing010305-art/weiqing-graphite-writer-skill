// Optional browser test. Intercept writes before they change the system clipboard.
const {chromium} = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {pathToFileURL} = require('node:url');

async function check(page) {
  const root = path.join(__dirname, '../examples');
  const errors = [];
  page.on('pageerror', err => errors.push(String(err)));
  await page.goto(pathToFileURL(path.join(root, '石墨极简_效果示例_预览.html')).href);
  await page.click('#widthBtn');
  assert.equal(await page.locator('main').evaluate(el => el.offsetWidth), 375);
  assert.match(await page.locator('#gzh-content').innerText(), /^QUOTE/);
  const png = fs.readFileSync(path.join(root, '石墨极简_效果示例_封面.png'));
  assert.deepEqual(await page.locator('#coverImage').evaluate(img => [img.naturalWidth, img.naturalHeight]), [1880, 800]);
  assert.equal(await page.locator('#gzh-content img').count(), 1);
  const download = page.waitForEvent('download');
  await page.click('#saveCover');
  assert(fs.readFileSync(await (await download).path()).equals(png));
  if (process.env.PREVIEW_SCREENSHOT) {
    await page.setViewportSize({width: 375, height: 840});
    await page.evaluate(() => window.scrollTo(0, 0));
    await page.screenshot({path: process.env.PREVIEW_SCREENSHOT});
  }
  for (const width of [375, 320, 1200]) {
    await page.setViewportSize({width, height: 850});
    if (width === 1200) await page.click('#widthBtn');
    assert.equal(await page.evaluate(() => document.documentElement.scrollWidth), width);
  }
  await page.evaluate(() => {
    window.writes = [];
    Object.defineProperty(navigator, 'clipboard', {value: {
      write: async ([item]) => {
        if (window.denyWrite) throw Error('denied');
        const data = {};
        for (const type of item.types) data[type] = await item.getType(type);
        window.writes.push(data);
      }
    }});
  });
  await page.click('#gzhCopyBtn');
  await page.waitForFunction(() => window.writes.length === 1);
  const paste = await page.evaluate(async () => {
    const html = await window.writes[0]['text/html'].text();
    const box = document.createElement('div');
    box.contentEditable = 'true';
    document.body.appendChild(box);
    box.focus();
    document.execCommand('insertHTML', false, html);
    const img = box.querySelector('img');
    await img.decode();
    const result = [img.naturalWidth, img.src.startsWith('data:image/png;base64,'),
                    box.querySelectorAll('button').length, box.innerText.startsWith('QUOTE')];
    box.remove();
    return result;
  });
  assert.deepEqual(paste, [1200, true, 0, true]);
  await page.click('#imageTools button');
  await page.click('#gzh-content img');
  await page.waitForFunction(() => window.writes.length === 3);
  const original = fs.readFileSync(path.join(root, 'images/flow.png')).toString('base64');
  assert(await page.evaluate(async encoded => {
    for (const data of window.writes.slice(1)) {
      const buf = await data['image/png'].arrayBuffer();
      if (btoa(Array.from(new Uint8Array(buf), x => String.fromCharCode(x)).join('')) !== encoded)
        return false;
    }
    return true;
  }, original));
  await page.click('#copyCover');
  await page.waitForFunction(() => window.writes.length === 4);
  assert(await page.evaluate(async () => {
    const data = window.writes[3]['image/png'];
    const original = await (await fetch(document.querySelector('#coverImage').src)).blob();
    const bytes = new Uint8Array(await original.arrayBuffer());
    const actual = new Uint8Array(await data.arrayBuffer());
    return actual.length === bytes.length && actual.every((x, i) => x === bytes[i]);
  }));
  await page.evaluate(() => {window.denyWrite = true;});
  await page.click('#imageTools button');
  await page.waitForFunction(() => document.querySelector('#gzhToast').innerText.includes('右键'));
  await page.evaluate(() => {document.querySelector('#gzh-content img').src = 'missing.png';});
  await page.waitForFunction(() => document.querySelector('#summary').classList.contains('bad'));
  assert.deepEqual(errors, []);
  console.log('Browser checks passed: QUOTE, layout, rich paste, PNG bytes, denied and missing image');
}

(async () => {
  const browser = await chromium.launch({channel: process.env.BROWSER_CHANNEL || undefined});
  try {
    const page = await browser.newPage();
    page.setDefaultTimeout(5000);
    await check(page);
  } finally {
    await browser.close();
  }
})().catch(error => {console.error(error); process.exitCode = 1;});
