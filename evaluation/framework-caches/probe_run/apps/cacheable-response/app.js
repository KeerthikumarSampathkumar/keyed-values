const express = require('express');
const cacheableResponse = require('cacheable-response');
const { build } = require('../echo');
const ssrCache = cacheableResponse({
  get: ({ req, res }) => {
    const b = build(req);
    const headers = { 'x-hit-id': String(b.n), 'content-type': 'application/json' };
    if (b.path.startsWith('/v/')) headers['vary'] = 'X-Tenant';
    return { data: b.body, headers };   // run 2: no explicit ttl (package default)
  },
  send: ({ data, headers, res }) => { for (const [k, v] of Object.entries(headers || {})) res.setHeader(k, v); res.end(data); }
});
const app = express();
app.use(express.text({ type: '*/*' }));
app.get('/p/:id', (req, res) => ssrCache({ req, res }));
app.post('/p/:id', (req, res) => ssrCache({ req, res }));
app.get('/v/:id', (req, res) => ssrCache({ req, res }));
app.listen(+process.env.PORT, '127.0.0.1');
