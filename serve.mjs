// Small static server for local use: node serve.mjs [port] [/sub/path]
import http from 'node:http'; import fs from 'node:fs'; import path from 'node:path'; import { fileURLToPath } from 'node:url';
const root = path.dirname(fileURLToPath(import.meta.url)), port = +process.argv[2] || 8106, base = (process.argv[3] || '').replace(/\/$/, ''), M = { html: 'text/html', js: 'text/javascript', mjs: 'text/javascript', css: 'text/css', json: 'application/json', svg: 'image/svg+xml', woff2: 'font/woff2', flac: 'audio/flac', webmanifest: 'application/manifest+json', bin: 'application/octet-stream' };
http.createServer((q, r) => {
  let p = decodeURIComponent(new URL(q.url, 'http://x').pathname); if (!p.startsWith(base + '/')) { r.writeHead(404).end(); return; } p = path.normalize(path.join(root, p.slice(base.length))); if (!p.startsWith(root)) { r.writeHead(403).end(); return; }
  if (fs.existsSync(p) && fs.statSync(p).isDirectory()) p = path.join(p, 'index.html'); if (!fs.existsSync(p)) { r.writeHead(404).end('not found'); return; } r.writeHead(200, { 'content-type': M[p.split('.').pop()] || 'application/octet-stream', 'cache-control': 'no-cache' }); fs.createReadStream(p).pipe(r);
}).listen(port, '127.0.0.1', () => console.log(`http://127.0.0.1:${port}${base}/`));
