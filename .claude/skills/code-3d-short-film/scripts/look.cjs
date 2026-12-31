#!/usr/bin/env node
// node look.cjs film.html out.jpg [960x540] '[{"t":1,"pos":[2,1,4],"look":[0,.6,0],"fov":40}, ...]'     Pictures from anywhere, not only from the film's cameras: for looking at a character or a set while you build it.
// Several pictures become out_0.jpg, out_1.jpg ... Prints the triangles of each.
const fs = require('fs'), path = require('path'), open = require('./browser.cjs'), [html, out, size, views] = process.argv.slice(2);
(async () => { const [w, h] = size.split('x').map(Number), [b, p] = await open(html, w, h), V = JSON.parse(views); fs.mkdirSync(path.dirname(path.resolve(out)), { recursive: true });
  for (let i = 0; i < V.length; i++) { const n = await p.evaluate(v => filmView(v), V[i]), f = V.length > 1 ? out.replace(/(\.\w+)$/, `_${i}$1`) : out; fs.writeFileSync(f, await p.screenshot({ type: 'jpeg', quality: 93, timeout: 100000 })); console.log(f, (n / 1000).toFixed(0) + 'k triangles'); } await b.close(); })().catch(e => { console.log('FAIL', e.message.slice(0, 800)); process.exit(1); });
