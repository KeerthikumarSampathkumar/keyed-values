# @tc-libs/app-cache

Astrazione cache per NestJS basata su `@nestjs/cache-manager`. Supporta due modalita:

- cache in-memory quando `enabled` e `false`
- cache Redis quando `enabled` e `true`

Il package viene usato soprattutto dai repository Mongo del monorepo per cacheare query e count.

## Registrazione

```ts
AppCacheModule.register(
  true,
  {
    enabled: true,
    ttl: 60_000, // millisecondi, come in cache-manager 7
    server: {
      host: '127.0.0.1',
      port: 6379,
    },
  },
  true,
);
```

Versione async:

```ts
AppCacheModule.registerAsync(
  true,
  {
    imports: [ConfigModule],
    inject: [ConfigService],
    useFactory: async (config: ConfigService) => ({
      enabled: true,
      ttl: 60_000,
      server: {
        host: config.getOrThrow<string>('REDIS_HOST'),
        port: config.getOrThrow<number>('REDIS_PORT'),
      },
    }),
  },
  true,
);
```

## Servizio esportato

`AppCacheService` espone i metodi usati dal resto del monorepo:

- `getCachedDataByQuery(functionName, find, options)`
- `getCachedDataByKey(key)`
- `saveToCache(key, data, options)`

Lato repository il pattern tipico e:

```ts
const { data, key } = await this.cache.getCachedDataByQuery(
  'findOne',
  find,
  options,
);

if (data) return data;

this.cache.saveToCache(key, result, options);
```

## Note operative

- La chiave cache viene derivata da `functionName`, filtro e opzioni tramite hash SHA1 Base64.
- La cache viene usata solo se il modulo e abilitato e l'operazione passa `options.caching.enabled`.
- Se vuoi una chiave custom puoi passare `options.caching.key`.
- Con `enabled` a `true` Redis è un'istanza Keyv con l'adapter `@keyv/redis`, passata in `stores`: `@nestjs/cache-manager` 12 ignora l'opzione `store`. Più processi con lo stesso Redis condividono la cache.
- `ttl` (del modulo e di `options.caching.ttl`) è in millisecondi, come in cache-manager 7.
- `prefix` (facoltativo) è il prefisso delle chiavi in Redis, `prefix::chiave`: separa applicazioni e ambienti che usano lo stesso Redis. Per esempio il nome dell'app con l'ambiente.
- Se Redis non risponde, le letture sono un miss e le scritture si perdono, senza errori per il chiamante: l'errore resta nel log come warning e il client ritenta la connessione, con un intervallo che cresce fino a 10 secondi.
- `registerAsync` passa `inject` anche alla factory della cache Redis.

## Export pubblici

```ts
import {
  AppCacheModule,
  AppCacheService,
  ICachingOptions,
} from '@tc-libs/app-cache';
```

## Sviluppo

```bash
nx build app-cache
nx test app-cache
```
