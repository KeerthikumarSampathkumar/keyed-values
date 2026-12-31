import { ResponseCache, computeCacheKey } from "/tmp/v82/clones/RelayPlane__proxy/src/response-cache.ts";
import * as os from "node:os"; import * as path from "node:path"; import * as fs from "node:fs";
const dir=fs.mkdtempSync(path.join(os.tmpdir(),"rp-"));
const c:any=new ResponseCache({enabled:true,cacheDir:dir,mode:"exact"} as any);
const base:any={model:"gpt-4o",messages:[{role:"user",content:"List three fruits"}],temperature:0};
const A={...base,response_format:{type:"json_object"}};  // caller A wants JSON
const B={...base};                                       // caller B wants plain text
const kA=c.computeKey(A), kB=c.computeKey(B);
c.set(kA,JSON.stringify({choices:[{message:{content:'{"fruits":["apple","pear","plum"]}'}}]}),{model:"gpt-4o",tokensIn:5,tokensOut:9,costUsd:0.0001});
const hit=c.get(kB);
console.log("same key:",kA===kB,"| caller B served:",hit?JSON.stringify(hit).slice(0,140):null);
