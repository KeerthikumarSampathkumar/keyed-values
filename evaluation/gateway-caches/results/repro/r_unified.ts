import { cacheKey, cacheGet, cacheSet } from "/tmp/v82/clones/happy520ai__unified-ai-system/packages/forge-core/src/llm-client-helpers.js";
const long="x".repeat(250);
const kA=cacheKey("SYSTEM "+long+" ALPHA","TASK "+long+" return JSON for module A",{});
const kB=cacheKey("SYSTEM "+long+" BETA","TASK "+long+" return JSON for module B",{});
console.log("keys equal:",kA===kB);
cacheSet(kA,"REPLY-FOR-MODULE-A");
console.log("caller B served:",cacheGet(kB));
process.exit(0);
