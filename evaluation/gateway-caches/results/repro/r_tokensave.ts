import { SemanticCache } from "/tmp/v82/clones/siliconvalleyglobal__TokenSaveOS/packages/semantic-cache/src/index.ts";
const embed=(t:string)=>{const v=new Array(26).fill(0);for(const ch of t.toLowerCase()){const i=ch.charCodeAt(0)-97;if(i>=0&&i<26)v[i]++}return v};
const c=new SemanticCache();
// caller A (model X, system prompt P1) stores a reply
c.store("Summarize the refund policy","REPLY-FOR-CALLER-A (model X, prompt P1)",embed);
// caller B (model Y, system prompt P2) asks the same words
console.log(JSON.stringify(c.lookup("Summarize the refund policy",embed)));
