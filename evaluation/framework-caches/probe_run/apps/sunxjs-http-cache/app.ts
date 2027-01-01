import { defineController, HttpFactory, HttpModule } from "@sunxjs/http";
import { cache } from "@sunxjs/http-cache";
let n = 0;
const handler = async (ctx: any) => {
  n++;
  const req = ctx.req as Request; const url = new URL(req.url);
  const h = (k: string) => req.headers.get(k) ?? "";
  const body = req.method === "POST" ? await req.text() : "";
  const inputs = { Authorization: h("authorization"), Cookie: h("cookie"), "X-Tenant": h("x-tenant"), Accept: h("accept"),
    "Accept-Language": h("accept-language"), "Accept-Encoding": h("accept-encoding"), Host: h("host"),
    "X-Forwarded-Proto": h("x-forwarded-proto"), path: url.pathname, query: url.search.replace(/^\?/, ""), method: req.method, body };
  const headers: Record<string, string> = { "content-type": "application/json", "x-hit-id": String(n) };
  if (url.pathname.startsWith("/v/")) headers["vary"] = "X-Tenant";
  return new Response(JSON.stringify({ hit_id: n, inputs }), { status: 200, headers });
};
const C = defineController("/", (r: any) => {
  r.get("/p/:id", handler); r.head("/p/:id", handler); r.post("/p/:id", handler);
  r.get("/v/:id", handler);
});
const app = await HttpFactory.create({
  providers: [C],
  imports: [HttpModule.forRoot({ middleware: [cache({ ttl: 60_000 })] })],
});
await app.listen(Number(process.env.PORT));
