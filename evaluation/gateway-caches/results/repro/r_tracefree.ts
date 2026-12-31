import { SemanticCache } from "/tmp/v82/clones/TTHBfo2__trace-free/src/cache/SemanticCache.ts";
const c:any=new SemanticCache({similarityThreshold:0.97});
const reqA:any={model:"model-X",temperature:0,messages:[{role:"system",content:"You are a support bot."},{role:"user",content:"How do I reset my password?"}]};
const reqB:any={model:"model-Y",temperature:1,tools:[{name:"t"}],messages:reqA.messages};
await c.set(reqA,{content:"REPLY-FROM-MODEL-X"} as any);
console.log("B served:",JSON.stringify(await c.get(reqB)));
