// Shared made-up echo handler for Express-style apps (see PLAN_ADDENDUM1.md section 3 for the contract)
let n = 0;
exports.build = (req) => {
  n++;
  const url = req.originalUrl || req.url; const [path, ...q] = url.split('?');
  const h = (k) => req.headers[k.toLowerCase()] || '';
  const inputs = { Authorization: h('authorization'), Cookie: h('cookie'), 'X-Tenant': h('x-tenant'), Accept: h('accept'),
    'Accept-Language': h('accept-language'), 'Accept-Encoding': h('accept-encoding'), Host: h('host'),
    'X-Forwarded-Proto': h('x-forwarded-proto'), path, query: q.join('?'), method: req.method,
    body: typeof req.body === 'string' ? req.body : '' };
  return { n, path, body: JSON.stringify({ hit_id: n, inputs }) };
};
exports.echo = (req, res) => {
  const b = exports.build(req);
  res.setHeader('X-Hit-Id', String(b.n));
  res.setHeader('Content-Type', 'application/json');
  if (b.path.startsWith('/v/')) res.setHeader('Vary', 'X-Tenant');
  res.statusCode = 200;
  if (res.send) res.send(b.body); else res.end(b.body);
};
