process.chdir("/tmp/v82/clones/MBAS89__voidmind");
const rc=require("/tmp/v82/clones/MBAS89__voidmind/src/services/responseCache.js");
const msgs=[{role:"user",content:"Name a colour"}];
// caller A used top_p 0.1/seed 1, caller B uses top_p 0.95/seed 99; same temperature and max_tokens.
// The cache functions accept only (model, messages, temperature, max_tokens), so those options cannot reach the key.
rc.setCachedResponse("llama3",msgs,0.2,100,{content:"REPLY-FOR-A",promptTokens:3,completionTokens:2,totalTokens:5});
console.log("B served:",JSON.stringify(rc.getCachedResponse("llama3",msgs,0.2,100)));
console.log("getCachedResponse declared params:",rc.getCachedResponse.length);
process.exit(0);
