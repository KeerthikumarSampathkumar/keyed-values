import { exactKey, exactGet, exactSet } from "/tmp/v82/clones/Abishek0070__JEV-model-router/src/cache/exact.ts";
const msgs=[{role:"user",content:"Name a colour"}];
const A:any={model:"model-X",messages:msgs,temperature:0}; const B:any={model:"model-Y",messages:msgs,temperature:0};
console.log("same key for different model:",exactKey(A)===exactKey(B));
exactSet(exactKey(A),{provider:"p",model:"model-X",content:"REPLY-FROM-X"} as any,60000 as any);
console.log("caller B served:",JSON.stringify(exactGet(exactKey(B))));
