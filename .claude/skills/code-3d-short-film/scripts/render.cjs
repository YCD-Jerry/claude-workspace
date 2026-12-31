#!/usr/bin/env node
// node render.cjs film.html outDir [--from f] [--to f] [--step n] [--at 1.2,3.5] [--size 1920x1080] [--jobs n]
// Frames are named by number and skipped when they exist: stop and start again at will. Delete only the frames a change touches.
const fs = require('fs'), os = require('os'), open = require('./browser.cjs'), [html, dir, ...r] = process.argv.slice(2), o = {}; for (let i = 0; i < r.length; i += 2) o[r[i].slice(2)] = r[i + 1];
(async () => {
  const [w, h] = (o.size || '1920x1080').split('x').map(Number); fs.mkdirSync(dir, { recursive: true }); let [b, p] = await open(html, w, h); const { LEN, FPS } = await p.evaluate(() => ({ LEN: film.LEN, FPS: film.FPS }));
  const want = o.at ? o.at.split(',').map(t => Math.round(t * FPS)) : Array.from({ length: Math.ceil(((o.to ?? LEN * FPS) - (o.from ?? 0)) / (o.step ?? 1)) }, (_, i) => +(o.from ?? 0) + i * (o.step ?? 1));
  const name = i => `${dir}/${String(i).padStart(5, '0')}.jpg`, todo = want.filter(i => !fs.existsSync(name(i))), jobs = Math.min(+(o.jobs || os.cpus().length), todo.length), t0 = Date.now(); let n = 0, bad = 0;
  const work = async ([b, p]) => { for (let i; (i = todo.shift()) !== undefined;) { await p.evaluate(t => filmFrame(t), i / FPS); fs.writeFileSync(name(i) + '.tmp', await p.screenshot({ type: 'jpeg', quality: 97, timeout: 100000 })); fs.renameSync(name(i) + '.tmp', name(i)); if (++n % 100 === 0) console.log(n, 'frames,', todo.length, 'left,', ((Date.now() - t0) / n / 1000).toFixed(2), 's each'); } await b.close(); };
  if (!jobs) { await b.close(); return console.log('nothing to do'); }
  await Promise.all([work([b, p]), ...Array.from({ length: jobs - 1 }, async () => work(await open(html, w, h)))]); console.log('done', n, 'frames in', ((Date.now() - t0) / 1000).toFixed(0), 's');
})().catch(e => { console.log('FAIL', e.message.slice(0, 600)); process.exit(1); });
