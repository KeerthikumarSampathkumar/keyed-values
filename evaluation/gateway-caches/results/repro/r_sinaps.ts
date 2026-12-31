import { ClusteredSemanticCache } from "/tmp/v82/clones/roedyrustam__sinapsai/src/core/ClusteredSemanticCache.ts";
const embed=async(t:string)=>{const v=new Array(26).fill(0.001);for(const ch of t.toLowerCase()){const i=ch.charCodeAt(0)-97;if(i>=0&&i<26)v[i]++}return v};
const c:any=new ClusteredSemanticCache({embedder:embed,similarityThreshold:0.95} as any);
const msgA:any=[{role:"user",content:[{type:"text",text:"What is in this picture?"},{type:"image_url",image_url:{url:"data:image/png;base64,AAAA-cat"}}]}];
const msgB:any=[{role:"user",content:[{type:"text",text:"What is in this picture?"},{type:"image_url",image_url:{url:"data:image/png;base64,BBBB-dog"}}]}];
await c.set(msgA,{reply:"A CAT"},{model:"m1"});
const hit=await c.get(msgB,{model:"m1"});
console.log("caller B (dog image) served:",JSON.stringify(hit?.value));
