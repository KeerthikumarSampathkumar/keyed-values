import { generateCacheKey } from "/tmp/v82/clones/mincrypt__vyrion/src/cache/index.ts";
const base:any={message:"List three fruits",provider:"openai",model:"gpt-4o",temperature:0};
const k1=generateCacheKey(base);
const k2=generateCacheKey({...base,responseFormat:"json"});
const k3=generateCacheKey({...base,tools:[{name:"lookup",description:"x",parameters:{}}]});
console.log(k1===k2,k1===k3);
