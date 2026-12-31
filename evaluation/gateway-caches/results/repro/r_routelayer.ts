import { SemanticCache } from "/tmp/v82/clones/carsonlabs__routelayer-js/src/cache.ts";
const c=new SemanticCache({threshold:0.9});
await c.set("What does the contract say about termination notice periods","REPLY-FOR-CONVERSATION-1");
console.log("caller B served:",await c.get("What does the contract say about termination notice periods"));
