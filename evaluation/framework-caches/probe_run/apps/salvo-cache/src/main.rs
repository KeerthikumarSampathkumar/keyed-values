use std::sync::atomic::{AtomicU64, Ordering};
use std::time::Duration;
use salvo::cache::{Cache, MokaStore, RequestIssuer};
use salvo::prelude::*;
static N: AtomicU64 = AtomicU64::new(0);
#[handler]
async fn echo(req: &mut Request, res: &mut Response) {
    let n = N.fetch_add(1, Ordering::SeqCst) + 1;
    let hv = |k: &str| req.headers().get(k).and_then(|v| v.to_str().ok()).unwrap_or("").to_string();
    let (a, c, t, ac, al, ae, ho, xf) = (hv("authorization"), hv("cookie"), hv("x-tenant"), hv("accept"), hv("accept-language"),
        hv("accept-encoding"), hv("host"), hv("x-forwarded-proto"));
    let path = req.uri().path().to_string();
    let query = req.uri().query().unwrap_or("").to_string();
    let method = req.method().as_str().to_string();
    let body = req.payload().await.map(|b| String::from_utf8_lossy(b).to_string()).unwrap_or_default();
    let inputs = serde_json::json!({"Authorization": a, "Cookie": c, "X-Tenant": t, "Accept": ac, "Accept-Language": al,
      "Accept-Encoding": ae, "Host": ho, "X-Forwarded-Proto": xf, "path": path, "query": query, "method": method, "body": body});
    res.headers_mut().insert("content-type", "application/json".parse().unwrap());
    res.headers_mut().insert("x-hit-id", n.to_string().parse().unwrap());
    if path.starts_with("/v/") { res.headers_mut().insert("vary", "X-Tenant".parse().unwrap()); }
    res.render(serde_json::json!({"hit_id": n, "inputs": inputs}).to_string());
}
#[tokio::main]
async fn main() {
    let cache = || Cache::new(MokaStore::builder().time_to_live(Duration::from_secs(60)).build(), RequestIssuer::default());
    let router = Router::new()
        .push(Router::with_path("p/{id}").hoop(cache()).goal(echo))
        .push(Router::with_path("v/{id}").hoop(cache()).goal(echo));
    let port = std::env::var("PORT").unwrap_or("3000".into());
    let acceptor = TcpListener::new(format!("127.0.0.1:{port}")).bind().await;
    Server::new(acceptor).serve(router).await;
}
