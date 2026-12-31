import { SemanticCache } from "/tmp/v82/clones/MacLeanLuke__neural-tools/packages/semantic-cache/src/index.ts";
const embed=async(t:string)=>{const v=new Array(26).fill(0.001);for(const ch of t.toLowerCase()){const i=ch.charCodeAt(0)-97;if(i>=0&&i<26)v[i]++}return v};
const c:any=new SemanticCache({embedder:embed,similarityThreshold:0.95} as any);
await c.set("Summarize our refund policy","REPLY-FOR-CALLER-A (model X, system prompt P1)");
console.log("caller B served:",await c.get("Summarize our refund policy"));
