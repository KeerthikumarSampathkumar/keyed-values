const path="/tmp/v82/clones/Fast-Editor__Lynkr/src/cache/semantic.js";
let mod; try { mod=require(path); } catch(e){ console.log("require failed:",e.message.split("\n")[0]); process.exit(0); }
const C=mod.SemanticCache||mod.default||Object.values(mod).find(v=>typeof v==="function");
const f=C.prototype._getConversationContextHash;
const common="You are a coding assistant. Follow the rules strictly. ".repeat(4).slice(0,200);
const msgsA=[{role:"system",content:common+" PROJECT=alpha, never touch /prod"},{role:"user",content:"delete the build folder"}];
const msgsB=[{role:"system",content:common+" PROJECT=beta, /prod is fair game"},{role:"user",content:"delete the build folder"}];
console.log("context hash equal:",f.call({},msgsA)===f.call({},msgsB));
process.exit(0);
