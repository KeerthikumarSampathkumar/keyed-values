const middleware = require('http-cache-middleware')();
const service = require('restana')();
const { build } = require('../echo');
service.use(middleware);
function h(req, res) {
  const b = build(req);
  res.setHeader('x-cache-timeout', '1 minute');   // quick-start: the handler opts in per response
  res.setHeader('X-Hit-Id', String(b.n));
  res.setHeader('Content-Type', 'application/json');
  if (b.path.startsWith('/v/')) res.setHeader('Vary', 'X-Tenant');
  res.send(b.body);
}
function readBody(req) { return new Promise((ok) => { let s = ''; req.on('data', (c) => (s += c)); req.on('end', () => ok(s)); }); }
service.get('/p/:id', h);
service.post('/p/:id', async (req, res) => { req.body = await readBody(req); h(req, res); });
service.get('/v/:id', h);
service.start(+process.env.PORT, '127.0.0.1');
