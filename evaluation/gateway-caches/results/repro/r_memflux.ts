import { buildCacheKey } from "/tmp/v82/clones/Brah-Timo__memflux/src/utils/hash.utils.ts";
// API takes only (model, prompt): temperature, system prompt, tools, images cannot reach the key.
console.log(buildCacheKey("gpt-x","Describe the image  "), buildCacheKey("gpt-x","describe the image")===buildCacheKey("gpt-x","Describe the image  "));
console.log("declared params:",buildCacheKey.length);
