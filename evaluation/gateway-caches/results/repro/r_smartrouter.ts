process.env.CACHE_ENABLED="true"; process.env.NODE_ENV="test";
const { getCached, setCached } = await import("/tmp/v82/clones/jayanti-prajapati__smart-ai-router/src/services/cache.ts");
const base:any={task:"summarize",input:"Summarise the refund policy"};
const reqA={...base,forceModel:"model-Y"};   // caller A forced model Y
const reqB={...base,forceModel:"model-Z"};   // caller B forces model Z
await setCached(reqA,{modelUsed:"model-Y",output:"REPLY-FROM-MODEL-Y"} as any);
console.log("caller B (forceModel Z) served:",JSON.stringify(await getCached(reqB)));
process.exit(0);
