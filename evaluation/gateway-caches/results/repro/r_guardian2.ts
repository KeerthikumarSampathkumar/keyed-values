import { ResponseCache } from "/tmp/v82/clones/Markgatcha__llm-guardian/src/core/response-cache.ts";
const c:any=new ResponseCache();
const msgs=[{role:"user",content:"Write a long essay on tides"}];
const kA=c.buildKey("model-x",msgs,[]);           // caller A, maxTokens 20
c.set(kA,{content:"Tides are (cut at 20 tokens)",provider:"p",usage:{promptTokens:1,completionTokens:20}} as any);
const kB=c.buildKey("model-x",msgs,[]);           // caller B, maxTokens 2000 (not an input to buildKey)
console.log("B served:",JSON.stringify(c.get(kB)));
