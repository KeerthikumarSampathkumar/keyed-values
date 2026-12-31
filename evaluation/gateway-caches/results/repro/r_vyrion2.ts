import { InMemoryCache, createCacheMiddleware } from "/tmp/v82/clones/mincrypt__vyrion/src/cache/index.ts";
const cache=new InMemoryCache();
const mw:any=createCacheMiddleware(cache);
let calls=0;
const mk=(extra:any)=>({request:{message:"List three fruits",provider:"openai",model:"gpt-4o",temperature:0,...extra}});
const next=(label:string)=>async()=>{calls++;return {content:label,provider:"openai",model:"gpt-4o"}};
const rA=await mw(mk({responseFormat:"json"}),next("JSON-REPLY-FOR-A"));
const rB=await mw(mk({}),next("PLAIN-REPLY-FOR-B"));
console.log("provider calls:",calls,"| caller B got:",JSON.stringify(rB).slice(0,100));
