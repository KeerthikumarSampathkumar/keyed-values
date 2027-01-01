# @nathapp/nestjs-cache

Enterprise-grade caching module for NestJS with multi-tier storage, tag-based invalidation, and distributed synchronization.

Built on top of [Cacheable](https://cacheable.org) and [Keyv](https://keyv.org) for high-performance L1/L2 caching.

## Features

- **Multiple strategies**: Memory, Distributed (Redis), Multi-Tier (L1 + L2), Legacy
- **Tag-based invalidation**: O(m) bulk cache clearing using Redis Sets
- **Distributed sync**: Automatic cross-instance cache synchronization via CacheableSync
- **Unified API**: Single `invalidate()` method with mode overloads (`key`, `pattern`, `tag`)
- **Redis URI support**: Parse `redis://` and `rediss://` URIs into connection objects
- **Metrics hooks**: Monitor hits, misses, sets, deletes, and errors
- **Health checks**: Built-in health check interface
- **Namespace support**: Isolated cache namespaces with auto-prefixed tags
- **Graceful degradation**: Fallback to memory when Redis is unavailable (MULTI_TIER)
- **Non-blocking mode**: Background L2 updates for low-latency responses

## Installation

```bash
npm install @nathapp/nestjs-cache cacheable @keyv/redis
# For distributed sync (MULTI_TIER with multiple instances):
npm install @qified/redis
```

## Quick Start

## Choosing a configuration with cachePreset

`cachePreset` builds the common MEMORY or MULTI_TIER options without changing `CacheModule`'s LEGACY default:

```typescript
import { CacheModule, cachePreset } from '@nathapp/nestjs-cache';
import { ConfigService } from '@nestjs/config';

CacheModule.registerAsync({
  inject: [ConfigService],
  useFactory: (cfg: ConfigService) => cachePreset({
    redisUrl: cfg.get('redis.url'),
    namespace: 'app',
  }),
});
```

Without a Redis URL (including an empty or whitespace-only value), the result is
`{ strategy: MEMORY, memory: { lruSize: 1000, ttl: '5m' } }`. With a Redis URL,
the result is MULTI_TIER with that same TTL for both tiers, `fallbackToMemory: true`,
and sync enabled with the given namespace. MULTI_TIER applies one TTL to both tiers
today. `distributed.keyPrefix` is not applied; the sync namespace is what isolates
two applications sharing one Redis, and without it the namespace falls back to
`'cache'`.

MULTI_TIER sync needs `@qified/redis` installed. If it is missing, sync is disabled
with a warning and the namespace isolation is lost.

### Memory Strategy (Single Instance)

```typescript
import { CacheModule, CacheStrategy } from '@nathapp/nestjs-cache';

@Module({
  imports: [
    CacheModule.register({
      strategy: CacheStrategy.MEMORY,
      memory: {
        lruSize: 1000,
        ttl: '5m',
      },
    }),
  ],
})
export class AppModule {}
```

### Distributed Strategy (Redis Only)

```typescript
CacheModule.register({
  strategy: CacheStrategy.DISTRIBUTED,
  distributed: {
    host: 'localhost',
    port: 6379,
    ttl: '10m',
  },
})
```

### Multi-Tier Strategy (L1 Memory + L2 Redis)

```typescript
CacheModule.register({
  strategy: CacheStrategy.MULTI_TIER,
  memory: {
    lruSize: 500,
    ttl: '1m',
  },
  distributed: {
    url: 'redis://localhost:6379',
    ttl: '10m',
  },
})
```

### Redis URI Configuration

```typescript
CacheModule.register({
  strategy: CacheStrategy.DISTRIBUTED,
  distributed: {
    url: 'redis://username:password@redis.example.com:6379/0',
    ttl: '10m',
  },
})
```

Individual fields override URI-parsed values:

```typescript
distributed: {
  url: 'redis://localhost:6379',
  port: 6380,  // Overrides port from URI
}
```

## Usage

### Basic Cache Operations

```typescript
import { Injectable } from '@nestjs/common';
import { CacheManager } from '@nathapp/nestjs-cache';

@Injectable()
export class UserService {
  constructor(private readonly cache: CacheManager) {}

  async getUser(id: string) {
    // Get with resolver (cache-aside pattern)
    return this.cache.get(
      ['USER', id],
      async () => this.userRepository.findById(id),
      60000, // TTL in ms
    );
  }

  async updateUser(id: string, data: UpdateUserDto) {
    await this.userRepository.update(id, data);
    // Invalidate cached user
    await this.cache.invalidate(['USER', id]);
  }
}
```

### Tag-Based Invalidation

Tags allow efficient bulk invalidation of related cache entries. Instead of scanning the entire keyspace (O(n)), tags use Redis Sets for O(m) complexity where m = number of tagged keys.

```typescript
@Injectable()
export class PostService {
  constructor(private readonly cache: CacheManager) {}

  async getPost(userId: string, postId: string) {
    return this.cache.get(
      ['USER', userId, 'POST', postId],
      async () => this.postRepository.findOne(postId),
      { tags: ['USER:' + userId + ':POSTS', 'USER:' + userId] },
    );
  }

  async setPost(userId: string, postId: string, data: Post) {
    await this.cache.set(
      ['USER', userId, 'POST', postId],
      data,
      60000,
      { tags: ['USER:' + userId + ':POSTS', 'USER:' + userId] },
    );
  }

  async deleteAllUserPosts(userId: string) {
    // Invalidate all posts for a user in one call (O(m))
    await this.cache.invalidate(
      ['USER', userId, 'POSTS'],
      { mode: 'tag' },
    );
  }

  async deleteAllUserData(userId: string) {
    // Invalidate everything for a user
    await this.cache.invalidate(
      ['USER', userId],
      { mode: 'tag' },
    );
  }
}
```

### `get()` Overloads

```typescript
// Basic get (returns cached value or null)
const value = await cache.get<User>(['USER', '123']);

// Get with resolver (cache-aside)
const user = await cache.get(['USER', '123'], () => fetchUser('123'));

// Get with resolver and explicit TTL
const user = await cache.get(['USER', '123'], () => fetchUser('123'), 60000);

// Get with resolver and tags (default 300s TTL)
const user = await cache.get(['USER', '123'], () => fetchUser('123'), {
  tags: ['USER:123'],
});

// Get with resolver, TTL, and tags
const user = await cache.get(['USER', '123'], () => fetchUser('123'), 60000, {
  tags: ['USER:123'],
});
```

### Unified `invalidate()` API

```typescript
// Exact key deletion (default)
await cache.invalidate(['USER', '123']);

// Explicit mode: exact key
await cache.invalidate(['USER', '123'], { mode: 'key' });

// Tag-based invalidation (O(m))
await cache.invalidate(['USER:123:POSTS'], { mode: 'tag' });

// Backward compatibility: group=true now maps to tag mode
await cache.invalidate(['USER', '123'], true);
```

### Batch Invalidation

```typescript
await cache.mInvalidate([
  { cacheKey: ['USER', '123'], mode: 'key' },
  { cacheKey: ['USER:456:POSTS'], mode: 'tag' },
  { cacheKey: ['SESSION:789'], mode: 'key' },
]);
```

### Fenced read-through

Opt in per `get()` call to coordinate a cache fill with key-mode invalidation. The fence
covers the resolver and cache write on a miss; a cache hit does not acquire the lock.
Both existing resolver overloads are supported:

```typescript
// Default TTL, fenced read-through
const session = await cache.get(
  ['SESSION', sessionId],
  () => loadSessionState(sessionId),
  { fence: true },
);

// Explicit TTL, fenced read-through
const sessionWithTtl = await cache.get(
  ['SESSION', sessionId],
  () => loadSessionState(sessionId),
  60_000,
  { fence: true },
);

// Coordinate revocation with a fill for this exact key
await cache.invalidate(['SESSION', sessionId], { fence: true });

// Batch key-mode invalidation; entries must all be key-mode
await cache.mInvalidate([
  { cacheKey: ['SESSION', sessionId], mode: 'key' },
  { cacheKey: ['SESSION', otherSessionId], mode: 'key' },
], { fence: true });
```

The lock is the application's `KEYED_LOCK` (`IKeyedLock` from
`@nathapp/nestjs-common/lock`) when `KeyedLockModule` is registered. Otherwise,
`CacheManager` uses an in-process lock. That fallback coordinates only within one
process; deployments with multiple replicas must register a Redis-backed lock to
coordinate across replicas.

If acquiring the lock fails before a fenced `get` enters its fill, the manager logs
one warning and calls the resolver once outside the lock. It returns the resolver's
value without caching it. If the lock cannot be acquired for a fenced invalidation,
the manager logs a warning, performs the delete outside the lock, and then rejects
with the lock error. The delete removes a cached value, but a fill may still write
after it, so treat the invalidation as unconfirmed and retry. A lock release failure
after a completed operation is also logged as a warning; a completed fenced `get`
still returns its value. Resolver and cache-write errors propagate.

A fenced `mInvalidate` processes its distinct, sorted fence keys in sequential chunks
of at most `FENCED_INVALIDATE_BATCH_SIZE` (100) keys, each chunk acquiring its locks
in ascending order and deleting its keys inside them. This keeps the nested locks
below the lock backends' in-flight caps (1000 keys), so a large batch is not atomic
across chunks. Every chunk is attempted. A chunk whose lock is unavailable is still
deleted, unfenced, and a warning is logged; a chunk whose delete fails may leave its keys
in place. Later chunks still run, each inside its own locks. After all chunks have run, the
call rejects with the first error, so an unfenced or failed chunk is unconfirmed: retry it.

Fencing is supported only for key-mode `invalidate` and `mInvalidate` entries;
tag and pattern modes are not fenceable. Fencing is refused when the invalidation
strategy is `BROKER`. The option applies to `get()` and these invalidation methods,
not to direct `set()` or other cache APIs. A resolver must not call a fenced
`get()` or fenced invalidation for its own key: re-entrancy is unsupported and
will deadlock with the in-process lock (or wait for the Redis lock to time out).

A fenced invalidation for a key waits for an in-flight fenced resolver for that
same key, so revocation latency is bounded by that resolver's duration. The
in-process fallback has no wait timeout; a hung resolver can therefore delay
invalidation indefinitely. In MULTI_TIER, synchronization broadcasts eviction to
other replicas after invalidation returns; their L1 eviction is not synchronous,
so a brief stale-read window remains. Concurrent fenced misses run their resolvers
one after another; the cache is not rechecked inside the lock.

For liveness-style values, cache an object such as `{ active: false }` rather than
a bare boolean, so an inactive result is distinguishable from a cache miss. On the
`MEMORY` strategy, evict these entries by key rather than by tag (tag invalidation
is not supported there).

### Namespaced Cache

```typescript
const postCache = cache.namespace('POSTS');

// All keys are auto-prefixed: POSTS:123
await postCache.set(['123'], postData, 60000, {
  tags: ['AUTHOR:456'],  // Stored as POSTS:AUTHOR:456
});

// Invalidate within namespace
await postCache.invalidate(['AUTHOR:456'], { mode: 'tag' });

// Invalidate all keys in namespace
await postCache.invalidateAll();

// Namespace names are cache-key parts, so special characters are stored
// percent-encoded: namespace('tenant@1') writes TENANT%401:123 and
// invalidateAll()/pattern invalidation match that same encoded prefix.
// Enhanced strategies (MEMORY, DISTRIBUTED, MULTI_TIER) keep a glob in the key
// as a glob, as above. With the legacy strategy cache-manager sanitizes the
// caller's key part, so there prefer a bare prefix: invalidate('1', { mode: 'pattern' }).
const tenantCache = cache.namespace('tenant@1');
await tenantCache.invalidate('1*', { mode: 'pattern' }); // pattern: TENANT%401:1*
```

### Metrics

```typescript
CacheModule.register({
  strategy: CacheStrategy.DISTRIBUTED,
  distributed: { host: 'localhost', port: 6379 },
  metrics: {
    onCacheHit: (ctx) => console.log(`HIT ${ctx.key} ${ctx.durationMs}ms`),
    onCacheMiss: (ctx) => console.log(`MISS ${ctx.key}`),
    onCacheSet: (ctx) => console.log(`SET ${ctx.key} ttl=${ctx.ttl}`),
    onCacheDelete: (ctx) => console.log(`DEL ${ctx.key}`),
    onCacheError: (ctx) => console.error(`ERR ${ctx.key}`, ctx.error),
  },
})
```

### Health Check

```typescript
const health = await cache.isHealthy();
// {
//   healthy: true,
//   timestamp: Date,
//   connections: [
//     { name: 'memory', status: 'connected' },
//     { name: 'redis', status: 'connected', latencyMs: 2 }
//   ],
//   stats: { ... }
// }
```

### Distributed Synchronization (CacheableSync)

For multi-instance deployments using `MULTI_TIER`, cache synchronization is **automatically enabled**. When one instance sets or deletes a key, all other instances update their L1 (memory) caches via Redis Pub/Sub.

```typescript
CacheModule.register({
  strategy: CacheStrategy.MULTI_TIER,
  memory: { ttl: '1m' },
  distributed: { host: 'localhost', port: 6379, ttl: '10m' },
  // sync is enabled by default for MULTI_TIER
  // To disable: sync: { enabled: false }
})
```

To use a custom namespace for sync isolation:

```typescript
sync: {
  enabled: true,
  namespace: 'my-service',
}
```

### Tag Configuration

```typescript
CacheModule.register({
  strategy: CacheStrategy.DISTRIBUTED,
  distributed: { host: 'localhost', port: 6379 },
  tags: {
    enabled: true,          // default: true when Redis available
    tagPrefix: '_TAG:',     // prefix for tag sets in Redis
    tagTtl: 86400,          // tag set TTL in seconds (24h)
    maxTagsPerKey: 10,      // max tags per cache entry
    maxKeysPerTag: 10000,   // safety limit per tag set
  },
})
```

A tag tracks at most `maxKeysPerTag` keys. Keys beyond this limit are not
tracked by that tag and therefore will not be invalidated through it; increase
`maxKeysPerTag` for tags that cover large sets of keys. `invalidateByTag()` now
rejects if Redis returns an error rather than reporting a successful invalidation.

`@CacheInvalidate({ byPattern: true })` supports glob patterns with the enhanced
strategies (`MEMORY`, `DISTRIBUTED`, and `MULTI_TIER`). Glob patterns are not
supported with the deprecated `CacheStrategy.LEGACY`.

## Cache Interceptor

Automatically cache HTTP responses:

```typescript
import { CacheInterceptor, CacheReqOptions } from '@nathapp/nestjs-cache';

@Controller('users')
@UseInterceptors(CacheInterceptor)
export class UserController {
  @Get(':id')
  @CacheReqOptions({ ttl: 60000 })
  getUser(@Param('id') id: string) {
    return this.userService.findById(id);
  }
}
```

### Locale entries and `@CacheInvalidate`

With `@CacheReqOptions({ isLocale: true })` (and `nestjs-i18n` installed), the interceptor stores
each entry under the key parts `[prefix, ...parts, 'LOCALE-<lang>']`. Parts are percent-encoded,
upper-cased and joined with `:`, so a route cached by URL is stored as
`USER:%2FUSERS%2F1:LOCALE-EN` and one with `cacheKey: '1'` as `USER:1:LOCALE-EN`. An exact-key
`@CacheInvalidate()` deletes `[prefix, ...parts]` only, so it does **not** clear these locale
entries. A `byPattern` route does not encode or sanitize its `cacheKey` parts (it only joins them
with `:` and upper-cases), so each part must already be in the stored form. End the key with a
`LOCALE-*` part to clear every locale of one entry:

```typescript
import { CacheInvalidate, sanitizeCacheKeyPart } from '@nathapp/nestjs-cache';

// Route cached with an explicit cacheKey ('1'): matches USER:1:LOCALE-EN, USER:1:LOCALE-ZH, ...
@CacheInvalidate({ prefix: 'user', cacheKey: ['1', 'LOCALE-*'], byPattern: true })

// Route cached by URL (the default key): the URL part must be encoded like the stored key,
// which sanitizeCacheKeyPart() does. Matches USER:%2FUSERS%2F1:LOCALE-EN, ...
@CacheInvalidate({
  prefix: 'user',
  cacheKey: (req) => [sanitizeCacheKeyPart(req.url), 'LOCALE-*'],
  byPattern: true,
})

// Or clear one locale explicitly: CacheManager encodes the parts itself.
await cacheManager.invalidate(['user', '/users/1', 'LOCALE-en']);
```

Pattern invalidation needs an enhanced strategy (`MEMORY`, `DISTRIBUTED` or `MULTI_TIER`). Do not
end the pattern in a bare `1*`: that also matches other ids such as `10`.

## Strategies Comparison

| Feature | MEMORY | DISTRIBUTED | MULTI_TIER | LEGACY |
|---------|--------|------------|------------|--------|
| L1 (Memory) | ✅ | ❌ | ✅ | ✅ |
| L2 (Redis) | ❌ | ✅ | ✅ | ❌ |
| Tag Invalidation | ❌ | ✅ | ✅ | ⚠️ Limited |
| Cross-Instance Sync | N/A | N/A | ✅ Auto | ❌ |
| Graceful Degradation | N/A | ✅ | ✅ | N/A |
| Non-Blocking | N/A | N/A | ✅ | N/A |
| Recommended | Dev/Test | Single Redis | **Production** | Migration only |

## Lifecycle and Resource Ownership

Enhanced strategies (`MEMORY`, `DISTRIBUTED`, `MULTI_TIER`) build a Cacheable
instance inside the module. When Nest shuts the application down,
`CacheModule` releases everything it created.

### Owned vs. consumer-provided resources

| Resource | Created by | Closed by |
|----------|------------|-----------|
| Cacheable instance + its Keyv store (`@keyv/redis`) | `@nathapp/nestjs-cache` | `cacheable.disconnect()` invoked by `CacheModule` on shutdown |
| `RedisMessageProvider` sync subscriber (`@qified/redis`) | `@nathapp/nestjs-cache` | Provider `disconnect()` invoked by `CacheModule` on shutdown |
| `invalidator` broker clients (LEGACY `invalidateOptions.enabled`) | `@nathapp/nestjs-cache` | Invalidation manager `close()` invoked by `CacheModule` on shutdown |
| External Keyv store / connection you inject yourself | Your application | Your application (`CacheModule` never touches it) |

`cacheable.disconnect()` does **not** close the `@qified/redis`
`RedisMessageProvider` subscriber, so the module closes it explicitly.
`MEMORY` has no sync provider, and `LEGACY` has no Cacheable instance, so those
disconnects are simply skipped.

### Shutdown behavior

- Runs on `OnApplicationShutdown` (`app.close()`, or the shutdown signal).
- The whole teardown is **memoized**: repeated/concurrent shutdowns disconnect
  each owned resource exactly once.
- Each resource is closed **independently**. If one disconnect throws or
  rejects, the remaining resources are still closed and Nest's shutdown is not
  aborted.
- Failures are logged with a sanitized message (no credentials or error
  payloads).

> `disconnectCacheableInstance()` is an internal helper and is not part of the
> public API surface. Do not depend on it directly.

## Migration from Legacy

### Before (Legacy)

```typescript
import { CacheModule } from '@nathapp/nestjs-cache';

CacheModule.register({
  // No strategy = LEGACY by default
  ttl: 300,
})
```

### After (Enhanced)

```typescript
import { CacheModule, CacheStrategy } from '@nathapp/nestjs-cache';

CacheModule.register({
  strategy: CacheStrategy.MULTI_TIER,
  memory: { lruSize: 1000, ttl: '5m' },
  distributed: { host: 'localhost', port: 6379, ttl: '10m' },
})
```

The `CacheManager` API is backward compatible — `get()`, `set()`, `invalidate()` all work the same way with enhanced strategies.

## Cache Key Sanitization

Cache key parts are percent-encoded before being joined with `:`. As of the current release, the
non-legacy sanitizer also encodes `:` itself (`:` → `%3a`, uppercased to `%3A` in resolved keys),
so parts containing a colon can no longer collide with different part splits — e.g.
`['a:b', 'c']` and `['a', 'b:c']` now resolve to different keys (`A%3AB:C` vs `A:B:C`).
Each key part is upper-cased, so cache keys are case-insensitive. Scope user data by user id;
do not use case-sensitive values such as tokens or share codes as keys unless you normalize
them first.

> ⚠️ This changes resolved keys for any part containing `:`. Existing cache entries built with such
> parts will miss once (a one-time invalidation / cold cache). If you have pinned keys that must
> keep their old form, build them with the legacy sanitizer:
> `sanitizeCacheKeyPart(part, true)` (legacy mode leaves `:` untouched). An empty parts array
> (`resolveCacheKey([])`) now throws instead of producing an empty key.

`mget(keys)` resolves each key the same way as `get()`. Pass the key parts, not a key you resolved
yourself: `mget([['user', id]])` reads what `set(['user', id], ...)` wrote, while an already-resolved
string such as `'USER:1'` is encoded again (`USER%3A1`) and misses.

---

## Deprecated APIs

> ⚠️ The following APIs are deprecated and will be removed in a future major release. Please migrate to the recommended alternatives.

### `InvalidateStrategy.BROKER`

**Deprecated.** Cross-instance cache invalidation is now handled by `CacheableSync` (built into `Cacheable`). The deprecated broker's pub/sub reconnects only when `retryAttempts` is set; use `CacheableSync` instead.

```typescript
// ❌ Deprecated
CacheModule.register({
  invalidate: {
    strategy: InvalidateStrategy.BROKER,
    transport: Transport.REDIS,
    options: { host: 'localhost', port: 6379 },
  },
})

// ✅ Replacement — use MULTI_TIER strategy (sync is automatic)
CacheModule.register({
  strategy: CacheStrategy.MULTI_TIER,
  distributed: { host: 'localhost', port: 6379 },
})
```

### `CacheInvalidateManager` / `RedisCacheInvalidateManager`

**Deprecated.** These classes are replaced by `CacheableSync` for enhanced strategies. They remain functional only for `CacheStrategy.LEGACY`.

### `invalidateByTag()` / `invalidateByTags()`

**Deprecated.** Use the unified `invalidate()` API with `{ mode: 'tag' }` instead.

```typescript
// ❌ Deprecated
await cache.invalidateByTag('USER:123:POSTS');
await cache.invalidateByTags(['USER:123:POSTS', 'USER:456:POSTS']);

// ✅ Replacement
await cache.invalidate(['USER:123:POSTS'], { mode: 'tag' });
await cache.mInvalidate([
  { cacheKey: ['USER:123:POSTS'], mode: 'tag' },
  { cacheKey: ['USER:456:POSTS'], mode: 'tag' },
]);
```

### `invalidateByPattern()`

**Deprecated.** Pattern-based invalidation uses O(n) SCAN which doesn't scale. Use tag-based invalidation instead.

```typescript
// ❌ Deprecated — O(n) keyspace scan
await cache.invalidateByPattern('USER:123:*');

// ✅ Replacement — O(m) tag-based
// First, set entries with tags:
await cache.set(['USER', '123', 'POST', '1'], data, 60000, {
  tags: ['USER:123:POSTS'],
});
// Then invalidate by tag:
await cache.invalidate(['USER:123:POSTS'], { mode: 'tag' });
```

> **Note:** `invalidateByPattern()` always deletes matching keys via SCAN in enhanced mode. It does not consult the tag registry, even when one is configured, so a glob pattern is never treated as a literal tag.

### `buildRedisUrl()`

**Deprecated.** Use `resolveRedisConnection()` to parse URIs into connection objects instead of building URL strings.

```typescript
// ❌ Deprecated
const url = buildRedisUrl({ host: 'localhost', port: 6379 });

// ✅ Replacement
const connection = resolveRedisConnection({ host: 'localhost', port: 6379 });
```

### `dipatch()` (typo alias)

**Deprecated.** Use the correctly spelled `dispatch()` method.

### `lib/inteceptor/` (typo directory)

**Deprecated.** Imports from `lib/inteceptor/` still work via barrel re-export but the implementation has moved to `lib/interceptor/`.

### `CacheStrategy.LEGACY`

**Deprecated.** The legacy strategy using `@nestjs/cache-manager` is maintained for backward compatibility but will be removed in a future major release. Migrate to `MEMORY`, `DISTRIBUTED`, or `MULTI_TIER`.

---

## API Reference

### `CacheManager`

| Method | Description |
|--------|-------------|
| `get<T>(keys, resolver?, ttlOrOptions?, options?)` | Get or resolve+cache a value |
| `getOnly<T>(keys)` | Get without resolver |
| `set<T>(keys, value, ttl?, options?)` | Set a value with optional tags |
| `mset<T>(list)` | Set multiple values |
| `mget(keys)` | Get multiple values |
| `invalidate(key, options?)` | Unified invalidation (key/pattern/tag modes) |
| `mInvalidate(list)` | Batch invalidation with mixed modes |
| `reset()` | Clear all cache entries |
| `touch(keys, ttl?)` | Extend TTL of a cached item |
| `namespace(name)` | Create a namespaced cache manager |
| `isHealthy()` | Health check |
| `getStats()` | Cache statistics (enhanced mode) |
| `isEnhancedMode()` | Check if using cacheable |
| `resolveKey(keyParts)` | Resolve key parts to string |

### `CacheModule`

| Method | Description |
|--------|-------------|
| `register(options)` | Synchronous registration |
| `registerAsync(options)` | Async registration with factory |

## License

See the root monorepo license.
