use std::sync::atomic::{AtomicU64, Ordering};
use std::time::Duration;
use axum::{Router, routing::get, http::{HeaderMap, Method, Uri, HeaderValue}, response::{IntoResponse, Response}};
use axum_response_cache::CacheLayer;
static N: AtomicU64 = AtomicU64::new(0);
async fn echo(method: Method, uri: Uri, headers: HeaderMap, body: String) -> Response {
    let n = N.fetch_add(1, Ordering::SeqCst) + 1;
    let h = |k: &str| headers.get(k).and_then(|v| v.to_str().ok()).unwrap_or("").to_string();
    let inputs = serde_json::json!({"Authorization": h("authorization"), "Cookie": h("cookie"), "X-Tenant": h("x-tenant"),
      "Accept": h("accept"), "Accept-Language": h("accept-language"), "Accept-Encoding": h("accept-encoding"),
      "Host": h("host"), "X-Forwarded-Proto": h("x-forwarded-proto"), "path": uri.path(), "query": uri.query().unwrap_or(""),
      "method": method.as_str(), "body": body});
    let mut resp = serde_json::json!({"hit_id": n, "inputs": inputs}).to_string().into_response();
    resp.headers_mut().insert("content-type", HeaderValue::from_static("application/json"));
    resp.headers_mut().insert("x-hit-id", HeaderValue::from_str(&n.to_string()).unwrap());
    if uri.path().starts_with("/v/") { resp.headers_mut().insert("vary", HeaderValue::from_static("X-Tenant")); }
    resp
}
#[tokio::main]
async fn main() {
    let layer = || CacheLayer::with_lifespan(Duration::from_secs(60));
    let app = Router::new()
        .route("/p/{id}", get(echo).post(echo).layer(layer()))
        .route("/p/{id}/", get(echo).post(echo).layer(layer()))
        .route("/v/{id}", get(echo).layer(layer()));
    let port = std::env::var("PORT").unwrap_or("3000".into());
    let l = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await.unwrap();
    axum::serve(l, app).await.unwrap();
}
