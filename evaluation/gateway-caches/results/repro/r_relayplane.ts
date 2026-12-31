import { computeCacheKey } from "/tmp/v82/clones/RelayPlane__proxy/src/response-cache.ts";
const base={model:"gpt-4o",messages:[{role:"user",content:"List three fruits"}],temperature:0};
const k1=computeCacheKey({...base});
const k2=computeCacheKey({...base,response_format:{type:"json_object"}});
const k3=computeCacheKey({...base,seed:7,n:2});
console.log(k1===k2,k1===k3);
