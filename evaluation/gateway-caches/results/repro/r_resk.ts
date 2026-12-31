import { buildCacheKey } from "/tmp/v82/clones/Resk-Security__resk-caching/src/cache/key.ts";
const a=buildCacheKey({query:"Summarize the Refund Policy"});
const b=buildCacheKey({query:"  summarize the refund   policy "});
console.log(a,b,a===b);
