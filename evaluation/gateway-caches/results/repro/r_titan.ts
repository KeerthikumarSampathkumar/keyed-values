import { getCachedResponse, setCachedResponse } from "/tmp/v82/clones/Djtony707__TITAN/src/agent/responseCache.ts";
// two different conversations that share the last user message and the same model, but different system prompt/history
const convA=[{role:"system",content:"You are a legal assistant for ACME."},{role:"user",content:"yes, do that"}];
const convB=[{role:"system",content:"You are a cooking assistant."},{role:"assistant",content:"Shall I delete all files?"},{role:"user",content:"yes, do that"}];
setCachedResponse(convA,"model-x","REPLY-IN-LEGAL-CONVERSATION");
console.log("conversation B served:",getCachedResponse(convB,"model-x"));
process.exit(0);
