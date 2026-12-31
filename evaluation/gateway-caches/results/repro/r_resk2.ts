import { inMemoryCache as c } from "/tmp/v82/clones/Resk-Security__resk-caching/src/cache/in-memory.ts";
import { buildCacheKey } from "/tmp/v82/clones/Resk-Security__resk-caching/src/cache/key.ts";
await (c as any).set(buildCacheKey({query:"Summarize the refund policy"}),"REPLY-STORED-BY-TENANT-A",60);
console.log("tenant B gets:",await (c as any).get(buildCacheKey({query:"SUMMARIZE THE REFUND POLICY"})));
