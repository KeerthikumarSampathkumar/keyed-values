import { ResponseCache } from "/tmp/v82/clones/Markgatcha__llm-guardian/src/core/response-cache.ts";
const c:any=new ResponseCache();
const msgs=[{role:"user",content:"Write a long essay on tides"}];
const k=c.buildKey("model-x",msgs,[]);
// caller A: maxTokens 20 (reply is cut short); caller B: maxTokens 2000. buildKey has no maxTokens/temperature parameter:
console.log(c.buildKey.length, k===c.buildKey("model-x",msgs,[]));
console.log("buildKey params:", c.buildKey.toString().split("\n")[0]);
