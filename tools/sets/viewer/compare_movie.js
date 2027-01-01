// Review a whole movie in 3D against its 2-D render: the page from build_movie_site.py
// at chosen moments (left), next to the video (right).
//   node compare_movie.js <site dir> <movie.mp4> <out.png> <seconds,seconds,...> ['[px,py,pz, tx,ty,tz, fov]' ...]
// With spots, each moment is seen from there instead (walking around), and the video is left out.
// A spot can also be one number: that camera of the set.
// THREE_DIR: a local three.js, if the CDN isn't reachable.
const { chromium } = require('playwright');
const http = require('http'), fs = require('fs'), path = require('path'), { execFileSync } = require('child_process');
const [site, video, out, secs, ...spots] = process.argv.slice(2);
const types = { '.js': 'text/javascript', '.html': 'text/html; charset=utf-8', '.json': 'application/json', '.txt': 'text/plain' };
const srv = http.createServer((q, r) => {
  const p = path.join(site, decodeURIComponent(q.url.split('?')[0]));
  fs.readFile(p, (e, d) => { if (e) { r.writeHead(404); r.end(); return; } r.writeHead(200, { 'Content-Type': types[path.extname(p)] || 'application/octet-stream' }); r.end(d); });
});
srv.listen(0, async () => {
  const b = await chromium.launch({ args: ['--use-gl=angle', '--use-angle=swiftshader', '--enable-unsafe-swiftshader'] });
  const pg = await b.newPage({ viewport: spots.length ? { width: 960, height: 540 } : { width: 720, height: 405 } });
  const T = process.env.THREE_DIR;
  if (T) await pg.route(/cdn\.jsdelivr\.net\/npm\/three@[^/]+\/(.*)/, r => {
    const f = path.join(T, r.request().url().replace(/.*three@[^/]+\//, ''));
    fs.existsSync(f) ? r.fulfill({ body: fs.readFileSync(f), contentType: 'text/javascript' }) : r.abort();
  });
  await pg.route(/fonts\.(googleapis|gstatic)\.com/, r => r.abort());
  pg.on('pageerror', e => console.log('page error:', e.message));
  pg.on('console', m => { if (m.type() === 'error' && !/ERR_FAILED/.test(m.text())) console.log('console:', m.text().slice(0, 600)); });
  await pg.goto(`http://localhost:${srv.address().port}/index.html`);
  await pg.waitForSelector('#start:not([hidden])', { timeout: 120000 });
  await pg.addStyleTag({ content: '.hud, #start { display: none !important; }' });
  const made = [], tmp = fs.mkdtempSync(path.join(path.dirname(path.resolve(out)), 'cmp-'));
  const list = secs.split(',').map(Number);
  for (let k = 0; k < Math.max(list.length, spots.length); k++) {
    const s = list[Math.min(k, list.length - 1)], f = path.join(tmp, `a${k}.png`);
    await pg.evaluate(s => window.__seek(s * 1000), s);
    await pg.waitForTimeout(250);
    if (spots.length) await pg.evaluate(s => Array.isArray(s) ? window.__look(s.slice(0, 3), s.slice(3, 6), s[6]) : window.__setCam(s), JSON.parse(spots[k]));
    await pg.waitForTimeout(500);
    await pg.screenshot({ path: f }); made.push(f);
    if (!spots.length) { const v = path.join(tmp, `b${k}.png`); execFileSync('ffmpeg', ['-v', 'error', '-y', '-ss', String(s), '-i', video, '-frames:v', '1', '-vf', 'scale=720:405', v]); made.push(v); }
  }
  await b.close(); srv.close();
  const cols = spots.length ? 2 : 4, n = made.length;
  execFileSync('python3', ['-c', `
import sys
from PIL import Image
cols = int(sys.argv[2]); ims = [Image.open(f).convert('RGB') for f in sys.argv[3:]]; W, H = ims[0].size
s = Image.new('RGB', (cols * (W + 4), -(-len(ims) // cols) * (H + 4)))
for k, i in enumerate(ims): s.paste(i, (k % cols * (W + 4), k // cols * (H + 4)))
s.save(sys.argv[1])`, out, String(cols), ...made]);
  fs.rmSync(tmp, { recursive: true });
  console.log('wrote', out);
});
