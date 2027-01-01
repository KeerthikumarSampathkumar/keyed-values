# nestjs-cache-service

[![CI](https://github.com/dtjldamien/nestjs-cache-service/actions/workflows/ci.yml/badge.svg)](https://github.com/dtjldamien/nestjs-cache-service/actions/workflows/ci.yml)
[![npm version](https://badge.fury.io/js/nestjs-cache-service.svg)](https://badge.fury.io/js/nestjs-cache-service)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)

A NestJS cache service with write-locking to prevent the thundering herd problem.

## Features

- **Write-locking**: Prevents multiple concurrent requests from triggering duplicate expensive operations
- **Cache-aside pattern**: Automatic cache population with `getOrSet()`
- **Multiple storage backends**: Works with Redis, PostgreSQL, MySQL, MongoDB, SQLite, Memcached, and more via [Keyv adapters](https://keyv.org/docs/storage-adapters/)
- **Multi-layer caching**: Support for L1 (in-memory) and L2 (persistent) cache layers
- **TypeScript**: Full type safety and IntelliSense support
- **Test coverage**: Comprehensive test coverage

## Installation

```bash
# Core dependencies
pnpm add @dtjldamien/nestjs-cache-service @nestjs/cache-manager cache-manager keyv

# Storage adapters (choose based on your needs)
pnpm add @keyv/redis      # For Redis
pnpm add @keyv/postgres   # For PostgreSQL
pnpm add @keyv/mysql      # For MySQL
pnpm add @keyv/mongo      # For MongoDB
pnpm add @keyv/sqlite     # For SQLite
```

## Quick Start

### 1. Import the CacheModule

```typescript
import { Module } from '@nestjs/common';
import { CacheModule } from '@dtjldamien/nestjs-cache-service';

@Module({
  imports: [
    CacheModule.registerAsync({
      useFactory: async () => ({
        // In-memory cache (default)
      }),
    }),
  ],
})
export class AppModule {}
```

### 2. Use CacheService in your services

```typescript
import { Injectable } from '@nestjs/common';
import { CacheService } from '@dtjldamien/nestjs-cache-service';

@Injectable()
export class UserService {
  constructor(private cacheService: CacheService) {}

  async getUser(userId: string) {
    return this.cacheService.getOrSet(
      `user:${userId}`,
      async () => {
        // This expensive operation will only run once
        // even if multiple requests arrive simultaneously
        return this.fetchUserFromDatabase(userId);
      },
      3600000, // 1 hour TTL
    );
  }

  private async fetchUserFromDatabase(userId: string) {
    // Your database query here
  }
}
```

## Configuration

### Storage Options

This package uses [Keyv](https://keyv.org/) for storage management, supporting multiple backends including Redis, PostgreSQL, MySQL, MongoDB, SQLite, and more. See the [Keyv documentation](https://keyv.org/docs/storage-adapters/) for all available adapters.

### Redis Configuration Examples

#### Basic Redis Setup

```typescript
import { Module } from '@nestjs/common';
import { CacheModule } from '@dtjldamien/nestjs-cache-service';
import KeyvRedis from '@keyv/redis';

@Module({
  imports: [
    CacheModule.registerAsync({
      useFactory: async () => ({
        stores: [new KeyvRedis('redis://localhost:6379')],
        ttl: 3600000, // 1 hour
      }),
    }),
  ],
})
export class AppModule {}
```

#### Redis with Options

```typescript
import { Module } from '@nestjs/common';
import { CacheModule } from '@dtjldamien/nestjs-cache-service';
import { Keyv } from 'keyv';
import KeyvRedis from '@keyv/redis';

@Module({
  imports: [
    CacheModule.registerAsync({
      useFactory: async () => ({
        stores: [
          new Keyv({
            store: new KeyvRedis({
              url: 'redis://localhost:6379',
              // Additional Redis options
              socket: {
                connectTimeout: 5000,
                keepAlive: true,
              },
            }),
            ttl: 3600000,
          }),
        ],
      }),
    }),
  ],
})
export class AppModule {}
```

### Environment-based Configuration

```typescript
import { Module } from '@nestjs/common';
import { CacheModule } from '@dtjldamien/nestjs-cache-service';
import { Keyv } from 'keyv';
import KeyvRedis from '@keyv/redis';

@Module({
  imports: [
    CacheModule.registerAsync({
      useFactory: async () => {
        // Use in-memory cache for testing
        if (process.env.NODE_ENV === 'test') {
          return {};
        }

        // Use Redis for production
        return {
          stores: [
            new Keyv({
              store: new KeyvRedis(`redis://${process.env.REDIS_HOST}:${process.env.REDIS_PORT}`),
            }),
          ],
        };
      },
    }),
  ],
})
export class AppModule {}
```

### Multi-Layer Caching

Combine multiple stores for optimal performance with L1 in-memory cache and L2 persistent storage:

```typescript
import { CacheModule } from '@dtjldamien/nestjs-cache-service';
import { Keyv } from 'keyv';
import KeyvRedis from '@keyv/redis';

@Module({
  imports: [
    CacheModule.registerAsync({
      useFactory: () => ({
        stores: [
          // L1: Fast in-memory cache (short TTL)
          new Keyv({ ttl: 60000 }), // 1 minute
          // L2: Redis for persistence (longer TTL)
          new Keyv({
            store: new KeyvRedis('redis://localhost:6379'),
            ttl: 3600000, // 1 hour
          }),
        ],
      }),
    }),
  ],
})
export class AppModule {}
```

### With Dependency Injection

```typescript
import { Module } from '@nestjs/common';
import { ConfigModule, ConfigService } from '@nestjs/config';
import { CacheModule } from '@dtjldamien/nestjs-cache-service';
import { Keyv } from 'keyv';
import KeyvRedis from '@keyv/redis';

@Module({
  imports: [
    ConfigModule.forRoot(),
    CacheModule.registerAsync({
      imports: [ConfigModule],
      inject: [ConfigService],
      useFactory: async (configService: ConfigService) => {
        const redisHost = configService.get('REDIS_HOST');
        const redisPort = configService.get('REDIS_PORT');

        return {
          stores: [
            new Keyv({
              store: new KeyvRedis(`redis://${redisHost}:${redisPort}`),
            }),
          ],
          ttl: 3600000, // Default 1 hour
        };
      },
    }),
  ],
})
export class AppModule {}
```

## API Reference

### CacheService

#### `get<T>(key: string): Promise<T | null>`

Get a value from cache. If a write operation is in progress for this key, this method will wait for the write to complete before reading.

```typescript
const value = await cacheService.get<UserData>('user:123');
```

#### `set(key: string, value: any, ttl: number): Promise<void>`

Set a value in cache with TTL (in milliseconds). This operation is protected by a write lock.

```typescript
await cacheService.set('user:123', userData, 3600000); // 1 hour
```

#### `del(key: string): Promise<void>`

Delete a value from cache.

```typescript
await cacheService.del('user:123');
```

#### `clear(): Promise<void>`

Clear all values from cache.

```typescript
await cacheService.clear();
```

#### `getOrSet<T>(key: string, factory: () => Promise<T>, ttl: number): Promise<T>`

Cache-aside pattern: Get from cache or execute factory function and cache the result.

This method prevents the thundering herd problem. If multiple requests arrive for the same uncached key simultaneously, only one will execute the factory function while others wait.

```typescript
const userData = await cacheService.getOrSet(
  `user:${userId}`,
  async () => {
    // This will only be called once, even with concurrent requests
    return await userRepository.findById(userId);
  },
  3600000, // 1 hour
);
```

## Usage Patterns

### Basic Caching

```typescript
// Manual cache management
const cached = await cacheService.get<string>('my-key');
if (!cached) {
  const data = await expensiveOperation();
  await cacheService.set('my-key', data, 60000);
  return data;
}
return cached;
```

### Cache-Aside Pattern (Recommended)

```typescript
// Automatic cache management with thundering herd prevention
const data = await cacheService.getOrSet('my-key', async () => expensiveOperation(), 60000);
```

### Cache Invalidation

```typescript
// Delete specific key
await cacheService.del('user:123');

// Clear all cache
await cacheService.clear();
```

### TTL Examples

```typescript
// 1 minute
await cacheService.set('key', value, 60 * 1000);

// 1 hour
await cacheService.set('key', value, 60 * 60 * 1000);

// 24 hours
await cacheService.set('key', value, 24 * 60 * 60 * 1000);
```

## Thundering Herd Prevention

The thundering herd problem occurs when multiple requests simultaneously attempt to regenerate the same expired cache entry, causing:

- Multiple expensive operations (API calls, database queries)
- Increased load on backend services
- Slower response times

This package solves this by using write locks:

```typescript
// Without write-locking (BAD):
// 10 simultaneous requests = 10 API calls

// With write-locking (GOOD):
// 10 simultaneous requests = 1 API call
const data = await cacheService.getOrSet(
  'expensive-key',
  async () => apiCall(), // Called only once
  3600000,
);
```

## How It Works

1. **First request** arrives for uncached key
   - Acquires write lock
   - Executes factory function
   - Caches result
   - Releases lock

2. **Concurrent requests** for same uncached key
   - Wait for write lock
   - Check cache again after lock acquired
   - Return cached value (no factory execution)

3. **Subsequent requests** for cached key
   - Return cached value immediately
   - No lock acquisition needed

## Testing

```bash
# Run tests
pnpm test

# Run tests with coverage
pnpm test:cov

# Run tests in watch mode
pnpm test:watch
```

## Building

```bash
# Build the package
pnpm build

# The output will be in the dist/ directory
```

## Migration Guide

### From Manual Cache Implementation

**Before:**

```typescript
import { CACHE_MANAGER } from '@nestjs/cache-manager';
import { Cache } from 'cache-manager';

constructor(@Inject(CACHE_MANAGER) private cacheManager: Cache) {}

async getData() {
  const cached = await this.cacheManager.get('key');
  if (cached) return cached;

  const data = await expensiveOp();
  await this.cacheManager.set('key', data, 60000);
  return data;
}
```

**After:**

```typescript
import { CacheService } from '@dtjldamien/nestjs-cache-service';

constructor(private cacheService: CacheService) {}

async getData() {
  return this.cacheService.getOrSet(
    'key',
    async () => expensiveOp(),
    60000,
  );
}
```

### From Internal CacheService

If you're migrating from an internal implementation:

1. Update imports:

```typescript
// Before
import { CacheService } from './shared/services/cache.service';

// After
import { CacheService } from '@dtjldamien/nestjs-cache-service';
```

2. Update module imports:

```typescript
// Before
import { CacheModule } from '@nestjs/cache-manager';

@Module({
  imports: [CacheModule.registerAsync({ ... })],
  providers: [CacheService],
  exports: [CacheService],
})

// After
import { CacheModule } from '@dtjldamien/nestjs-cache-service';

@Module({
  imports: [CacheModule.registerAsync({ ... })],
  // CacheService is now provided by CacheModule
})
```

3. The API remains identical - no code changes needed in services using CacheService

## License

MIT

## Contributing

We welcome contributions to improve this package. Please follow these guidelines:

### Development Setup

1. Fork and clone the repository
2. Install dependencies:
   ```bash
   pnpm install
   ```
3. Create a feature branch:
   ```bash
   git checkout -b feature/your-feature-name
   ```

### Code Standards

- Follow the NestJS module best practices documented in [AGENTS.md](./AGENTS.md)
- Write TypeScript with strict type safety (no `any` types)
- Maintain 100% test coverage for new features
- Use meaningful commit messages following conventional commits format

### Before Submitting

1. **Run tests**: Ensure all tests pass

   ```bash
   pnpm test
   ```

2. **Check coverage**: Maintain 100% coverage

   ```bash
   pnpm test --coverage
   ```

3. **Build successfully**: Verify the build works

   ```bash
   pnpm build
   ```

4. **Lint and format**: Code should pass linting
   ```bash
   pnpm lint
   ```

### Pull Request Process

1. Update the README.md with details of changes if needed
2. Add tests for any new functionality
3. Ensure the PR description clearly describes the problem and solution
4. Reference any related issues in the PR description

### Code Review Guidelines

- Code must follow TypeScript best practices (see [AGENTS.md](./AGENTS.md))
- All public APIs must have JSDoc comments
- Breaking changes require a major version bump
- New features should include usage examples

For detailed NestJS and TypeScript best practices, see [AGENTS.md](./AGENTS.md).

## Support

For questions or issues, please open an issue in the repository or contact the maintainers.
