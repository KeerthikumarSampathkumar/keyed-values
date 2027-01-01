
# Koa Static Resolver
> Koa static file resolver, dirs, default index, path replace, cache, livereload, gzip

[![](https://img.shields.io/npm/v/koa-static-resolver)](https://www.npmjs.com/package/koa-static-resolver)
[![](https://badgen.net/npm/dw/koa-static-resolver)](https://www.npmjs.com/package/koa-static-resolver)
![](https://img.shields.io/github/license/cenfun/koa-static-resolver)

## Install 
```sh
npm install koa-static-resolver --save
```

## Usage
```js
const Koa = require('koa');
const KSR = require('koa-static-resolver');
const app = new Koa();
app.use(KSR({
    dirs: ["./static/"],
    defaultIndex: "index.html"
}));
app.listen(8080);
```

## Options

All options are optional; `KSR()` uses the defaults below. Sizes are in bytes unless noted otherwise.
`Handler` is a synchronous or asynchronous function `(ctx, options, item) => void | Promise<void>`.
`BeforeHandler` has the same return type but receives only `(ctx, options)`. Providing a handler replaces
that stage's built-in behavior.

| Option | Type | Default | Description |
| --- | --- | --- | --- |
| `dirs` | `string[]` | `['./static/']` | Static roots, searched in order. |
| `include` | `Array<string \| RegExp>` | `[]` | Allow files matching any rule; an empty list adds no inclusion restriction. Rules use regex matching, not globs. |
| `exclude` | `Array<string \| RegExp>` | `[]` | Deny files matching any rule, including default indexes and symlink targets. Exclusion takes precedence over inclusion. |
| `defaultIndex` | `string \| string[]` | `'index.html'` | Directory index filename or ordered candidates; select the first existing, allowed file. An empty array disables directory indexes. |
| `dotfiles` | `boolean` | `false` | Allow hidden files and hidden directories when enabled; include/exclude rules still apply. |
| `beforeHandler` | `BeforeHandler` | No-op | Run before static lookup for an otherwise unhandled GET/HEAD request; a response handled here is preserved. |
| `replace` | `Record<string, string> \| null` | `null` | Request-path replacements; keys are compiled as global regular expressions. |
| `replaceHandler` | `Handler` | Built-in | Apply `replace` rules to `item.path` before file lookup. |
| `headers` | `Record<string, string> \| null` | `null` | Additional response headers for an allowed file. |
| `headersHandler` | `Handler` | Built-in | Apply `headers` before conditional-response and body processing. |
| `maxAge` | `number \| null` | `null` | Browser cache lifetime in seconds; `null` leaves Cache-Control unchanged. |
| `maxAgeHandler` | `Handler` | Built-in | Set `Cache-Control: max-age=...` when `maxAge` is configured and no Cache-Control header exists. |
| `cache` | `object \| null` | `null` | Enable the in-memory response cache with a dedicated object, such as `{}`; disabled by default. |
| `cacheMaxLength` | `number` | `10485760` (10 MiB) | Maximum source-file and cached-body size eligible for caching. Larger source files are streamed without built-in gzip or livereload, even when caching is disabled. |
| `cacheMaxBytes` | `number` | `67108864` (64 MiB) | Total cached response-body byte limit, enforced with LRU eviction; not a total process-memory limit. |
| `cacheMaxEntries` | `number` | `1000` | Maximum number of cache entries; gzip and identity variants count separately. |
| `getCacheHandler` | `Handler` | Built-in | Look up the file's encoding-specific cache entry and validate its metadata. |
| `setCacheHandler` | `Handler` | Built-in | Store an eligible response body within cache limits; skip HEAD and cache hits. |
| `fileBodyHandler` | `Handler` | Built-in | Read a small file asynchronously or create a file stream above `cacheMaxLength`; skipped for HEAD. |
| `livereload` | `string` | `''` | Text or script to inject before the last `</body>` in buffered `.html` files, or append if that tag is absent. |
| `livereloadHandler` | `Handler` | Built-in | Apply `livereload` injection and update the resulting content length. |
| `gzip` | `boolean` | `true` | Enable built-in gzip for eligible buffered files when caching is enabled and the client accepts gzip. |
| `gzipMinLength` | `number` | `1024` | Original file size must be strictly greater than this value to qualify for gzip. |
| `gzipTypes` | `string[]` | `['.html', '.css', '.js', '.svg', '.xml']` | File extensions eligible for built-in gzip. |
| `gzipHandler` | `Handler` | Built-in | Compress an eligible body asynchronously and update its encoding and length. |
| `fileHeadHandler` | `Handler` | Built-in | Set response length, Last-Modified, and content encoding; omit unknown transformed lengths for HEAD. |
| `afterHandler` | `Handler` | No-op | Run after normal static processing; `item` may be undefined when no file is served. |

All three cache limits must be non-negative safe integers. Built-in HEAD handling skips body creation,
livereload, gzip, and cache writes; do not put authentication exclusively in body-processing hooks.
Overriding any handler disables automatic conditional short-circuiting; see [Conditional requests](#conditional-requests)
and [Custom handlers and streams](#custom-handlers-and-streams) for hook responsibilities.

## Default index

`defaultIndex` accepts a filename or an ordered list of candidates. The default remains `'index.html'`.

```js
app.use(KSR({
    dirs: ['./static/'],
    defaultIndex: ['index.html', 'index.htm', 'default.html']
}));
```

For a directory request, candidates are checked in order and lookup stops at the first existing, allowed
regular file. Missing files, directories, and candidates rejected by root containment, dotfile, or
include/exclude checks are skipped. Symlink targets must pass the same checks. If no candidate qualifies,
lookup continues in the next configured static root; `dirs` order takes precedence over candidate order.

Set `defaultIndex: []` to disable automatic directory indexes; explicitly requested files still work.
Direct file requests do not inspect index candidates. Each instance copies a supplied candidate array,
and directory requests recheck candidate priority even when a fallback file is already cached.

## cache
```js
app.use(KSR({
    dirs: ["./static/"],
    //server cache (Memory)
    cache: {},
    //do NOT cache big size file
    cacheMaxLength: 10 * 1024 * 1024,
    //total cached body bytes and maximum number of entries (LRU)
    cacheMaxBytes: 64 * 1024 * 1024,
    cacheMaxEntries: 1000,
    //browser cache header: max-age=<seconds>
    maxAge: 600
}));
```

Files larger than `cacheMaxLength` are streamed without buffering, gzip, or livereload injection.
Smaller files are read and compressed asynchronously. `HEAD` requests only return metadata;
when a transformed representation is not cached, its `Content-Length` may be omitted.
Cache entries are separated by content encoding. All three cache limits must be non-negative safe integers.
The built-in cache maintains an incremental byte count and a `Map`-based LRU index instead of rescanning
all bodies on each write. Pre-populated entries are indexed once. Treat managed cache entries as read-only;
custom cache handlers are responsible for their own accounting and eviction policies.

Cold requests are processed independently. Once a response is cached, later requests reuse its body
without reading or compressing the file again; current file metadata and access rules are still checked.

Use a dedicated cache object for each middleware instance, especially when transformation options differ.
The built-in cache key contains only the absolute file path and content encoding: it does **not** vary by
user, tenant, cookies, authorization, or other request headers. If custom hooks generate request-specific
content, disable the built-in cache or implement both cache hooks with appropriately isolated keys.
A separate cache per middleware instance does not isolate different users within the same instance.

`cacheMaxBytes` limits cached response-body bytes, not total process memory. Concurrent reads/compression,
active responses, strings, and metadata consume additional memory. This middleware does not schedule or
limit concurrent requests; configure connection limits, rate limits, and timeouts at the HTTP server or
reverse proxy. Set `cacheMaxLength: 0` to stream all nonempty files without buffered transformations.

Each buffered request owns its read and gzip operation. If its client disconnects, built-in operations are
aborted and later processing stages and cache writes are skipped. Running custom hooks cannot be forcibly
stopped; custom streams and allocations remain the hook author's responsibility.

## Conditional requests

With the built-in handlers, allowed GET and HEAD requests honor `If-Modified-Since` using `Last-Modified`.
`If-None-Match` is also honored when an ETag is configured, for example through `headers: { ETag: '"v1"' }`;
ETags are not generated automatically. Fresh requests return `304` with no body, without reading,
compressing, streaming, or populating a cache entry. ETag precedence and request `Cache-Control: no-cache`
are delegated to Koa's freshness handling. Path checks and downstream denial handling happen first.

Overriding any handler disables automatic conditional short-circuiting: custom handlers retain their
per-request execution and must implement their own validators if needed. This avoids skipping custom
side effects.

## Security

See the [security policy](SECURITY.md) for private reports and [security notes](docs/security.md)
for historical fixes. Cross-mount and external-symlink disclosures in **1.0.1–1.0.6**
were fixed in **1.0.7**. Versions **1.0.1–1.0.6** are deprecated on npm;
upgrade to at least 1.0.7, preferably the latest stable release.

- Serve a dedicated public directory, separate from uploads and configuration files.
  Keep served files and parent directories read-only to untrusted users; use least-privilege permissions.
- Options arrays are isolated per instance. Explicit cache objects are not cloned: use a separate
  cache per instance, and disable or customize caching for user-specific bodies.
- Dotfiles and hidden directories are denied by default. Enable `dotfiles` only intentionally;
  include/exclude rules apply to final files, default indexes, and symlink targets.
- Authenticate before protected mounts. Only unhandled bodyless 404s permit static fallback;
  return 401/403, set a body, or end the response to deny access. Merely skipping `next()`
  in a downstream middleware does not stop upstream fallback. File-selection rules are not authorization.
- Paths are revalidated even on cache hits, but validation and opening are not atomic:
  concurrent filesystem replacement remains a risk.
- Treat regex options as trusted configuration; avoid user-generated patterns and excessive backtracking.

## livereload
```js
app.use(KSR({
    dirs: ["./static/"],
    livereload: '\n<script src="/livereload.js"></script>\n'
}));
//only inject to .html
```

## gzip
```js
app.use(KSR({
    dirs: ["./static/"],
    cache: {},
    gzip: true,
    gzipMinLength: 1024,
    gzipTypes: [".html", ".css", ".js", ".svg", ".xml"]
}));
//require headers with "Accept-Encoding": "gzip"
```

Built-in gzip requires `cache` to be enabled, a supported extension, and an original file size greater than
`gzipMinLength` and no greater than `cacheMaxLength`. It is enabled by default when those conditions hold.
Gzip and identity responses use separate cache entries, and eligible responses include `Vary: Accept-Encoding`.

## include/exclude
```js
app.use(KSR({
    dirs: ["./static/"],
    include: ["include/folder", /RegExp/],
    exclude: ["exclude/folder", /RegExp/]
}));
// any files not matched include/folder will be 404 not found
// any files matched exclude/folder will be 404 not found
// support RegExp
```

Both strings and `RegExp` values use regular-expression matching, not literal substring or glob matching.
Escape regex metacharacters in string patterns when they should be literal. Rules are checked against
normalized forward-slash paths with the configured `dirs` prefix; default indexes are checked as final
files, and symlink aliases and targets must both pass the rules.

## replace
```js
app.use(KSR({
    dirs: ["./static/"],
    replace: {
      "from_path": "to_path"
    }
}));
//when request /from_path/some_next_path/, will be replaced with /to_path/some_next_path/ to find out file path
```

Each key is compiled with `new RegExp(key, 'g')`, not treated as a literal path prefix. Regex metacharacters
and replacement tokens follow JavaScript `String.replace` semantics. Root containment and file-selection
checks still apply after replacement.

## Custom handlers and streams

The options argument is optional (`KSR()` uses the defaults). Handler options accept synchronous callbacks
returning `void` or asynchronous callbacks returning `Promise<void>`, and can override individual processing
stages. A handler that replaces `item.body` must also set `item.contentLength` to the resulting byte length (or customize `fileHeadHandler` for unknown lengths).
Built-in HEAD handling skips body creation, livereload, compression, and cache writes; do not rely on
body-processing hooks for authentication.

The middleware owns file streams created by its default body handler. It retains early stream errors for
Koa to handle, destroys the original stream on hook failure, and closes it when the response finishes or
the client disconnects, even if a hook replaces the response body. Replacing a body with a piped stream
does not immediately destroy its source. Custom handlers remain responsible for other streams they create.

## headers
```js
app.use(KSR({
    dirs: ["./static/"],
    headers: {
      "header_key": "header_value"
    }
}));
```

## Purpose and design principles

Koa Static Resolver is a lightweight middleware for safely resolving and serving static files in Koa,
with optional in-memory caching and gzip to reduce repeated file reads, compression work, and transfer size.
Its focus is a clear, maintainable static-file pipeline, not a general-purpose request scheduler or a
replacement for a production reverse proxy.

**Keeping the implementation simple must not come at the expense of security, HTTP correctness, or performance.**

- **Secure by default:** enforce static-root containment and file-selection rules, deny hidden files by
  default, and preserve authentication denials and existing responses. Cache hits must not bypass access
  checks. Keep security regression tests when simplifying internals.
- **Efficient by design:** use asynchronous I/O, stream large files, bound cached data, reuse cached bodies
  and gzip representations, and avoid body processing for HEAD and fresh conditional requests. Close owned
  streams and cancel abandoned buffered operations. Evaluate additional optimizations against measured
  workloads rather than adding coordination machinery speculatively.
- **Small, predictable scope:** favor straightforward per-request processing and a small configuration
  surface. Preserve useful hooks without introducing shared-task lifecycles or overload responses merely
  to manage concurrency. Simplifications must retain correctness and resource-cleanup tests.

The middleware owns safe file resolution, response correctness, and its cache and I/O lifecycle.
Applications remain responsible for authentication policy and trusted, read-only static directories;
HTTP servers or reverse proxies should enforce connection limits, rate limits, and timeouts.
These deployment responsibilities complement, rather than replace, the middleware's safety and efficiency.

## Tests

Testing requires Node.js >= 22.15.0. Tests use `node:test` and run through Monocart Coverage Reports:

```sh
npm test
# Run a single test file
npx mcr test ./test/security.test.js
```

The terminal shows the coverage summary; the HTML report is written to `.temp/coverage/index.html`.
Whenever MCR generates a coverage report, `mcr.config.js`'s `onEnd` hook updates the marked table below
directly from `coverageResults.summary`. This includes single-file and filtered runs, and failed runs
that still generate a report. The table reflects the latest generated report, not necessarily a full-suite
or passing run. Run `npm test` to refresh it with full-suite coverage. Test counts remain in the terminal;
do not edit the generated block manually.

<!-- test-results:start -->
Latest generated coverage for the runtime JavaScript in `lib/`:

| Metric | Coverage |
| --- | ---: |
| Bytes | 100.00% |
| Statements | 100.00% |
| Branches | 100.00% |
| Functions | 100.00% |
| Lines | 100.00% |
<!-- test-results:end -->

Coverage measures executed code, not a guarantee of security or performance. Tests include path and
access-control regressions, cache limits and encoding isolation, conditional requests, independent
concurrent processing, and stream/disconnect cleanup. Rerun `npm test` after changes for current results.

Test entry points are `test/*.test.js`; helper servers and child-process fixtures live in `test/fixtures/`.
HTTP fixtures listen on random ports on `127.0.0.1`; there is no separate development server command.
