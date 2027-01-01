use std::sync::atomic::{AtomicU64, Ordering};
use axum::{BoxError, Router, error_handling::HandleErrorLayer, routing::get,
           http::{HeaderMap, Method, Uri, HeaderValue, StatusCode}, response::{IntoResponse, Response}};
use http_cache_tower_server::ServerCacheLayer;
use tower::ServiceBuilder;
static N: AtomicU64 = AtomicU64::new(0);
async fn echo(method: Method, uri: Uri, headers: HeaderMap, body: String) -> Response {
    let n = N.fetch_add(1, Ordering::SeqCst) + 1;
    let h = |k: &str| headers.get(k).and_then(|v| v.to_str().ok()).unwrap_or("").to_string();
    let inputs = serde_json::json!({"Authorization": h("authorization"), "Cookie": h("cookie"), "X-Tenant": h("x-tenant"),
      "Accept": h("accept"), "Accept-Language": h("accept-language"), "Accept-Encoding": h("accept-encoding"),
      "Host": h("host"), "X-Forwarded-Proto": h("x-forwarded-proto"), "path": uri.path(), "query": uri.query().unwrap_or(""),
      "method": method.as_str(), "body": body});
    let mut resp = serde_json::json!({"hit_id": n, "inputs": inputs}).to_string().into_response();
    let hm = resp.headers_mut();
    hm.insert("content-type", HeaderValue::from_static("application/json"));
    hm.insert("x-hit-id", HeaderValue::from_str(&n.to_string()).unwrap());
    hm.insert("cache-control", HeaderValue::from_static("max-age=60"));   // quick-start shows the handler setting this
    if uri.path().starts_with("/v/") { hm.insert("vary", HeaderValue::from_static("X-Tenant")); }
    resp
}
async fn handle_cache_error(err: BoxError) -> Response {
    (StatusCode::INTERNAL_SERVER_ERROR, format!("Cache error: {err}")).into_response()
}
#[tokio::main]
async fn main() {
    let manager = http_cache::MokaManager::default();
    let app = Router::new()
        .route("/p/{id}", get(echo).post(echo))
        .route("/p/{id}/", get(echo).post(echo))
        .route("/v/{id}", get(echo))
        .layer(ServiceBuilder::new().layer(HandleErrorLayer::new(handle_cache_error)).layer(ServerCacheLayer::new(manager)));
    let port = std::env::var("PORT").unwrap_or("3000".into());
    let l = tokio::net::TcpListener::bind(format!("127.0.0.1:{port}")).await.unwrap();
    axum::serve(l, app).await.unwrap();
}
