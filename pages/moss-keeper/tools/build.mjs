// node tools/build.mjs [entry=src/main.js] [out=index.html]
import { build } from 'esbuild';
import fs from 'fs';
const entry = process.argv[2] || 'src/main.js', out = process.argv[3] || 'index.html';
const r = await build({ entryPoints: [entry], bundle: true, format: 'iife', minify: process.argv.includes('--min'), write: false, target: 'es2020', legalComments: 'none' });
const js = r.outputFiles[0].text.replace(/<\/script/g, '<\\/script');
const tplPath = entry.replace(/\.js$/, '.html');
const tpl = fs.existsSync(tplPath) ? fs.readFileSync(tplPath, 'utf8') : '<!doctype html><html><head><meta charset="utf-8"></head><body><script>/*__JS__*/</script></body></html>';
fs.writeFileSync(out, tpl.replace('/*__JS__*/', () => js));
console.log(out, (fs.statSync(out).size / 1024).toFixed(0) + ' KB');
