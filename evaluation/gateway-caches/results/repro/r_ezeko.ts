import { wrapOpenAI } from "/tmp/v82/clones/Ezeko__semanticcache/src/index.ts";
let upstream=0;
const fake:any={chat:{completions:{create:async(b:any)=>{upstream++;return {id:"r"+upstream,object:"chat.completion",created:1,model:b.model,choices:[{index:0,message:{role:"assistant",content:"REPLY("+b.model+", temp "+b.temperature+")"},finish_reason:"stop"}],usage:{prompt_tokens:1,completion_tokens:1,total_tokens:2}}}}}};
const c:any=wrapOpenAI(fake,{} as any);
const messages=[{role:"user",content:"Give me a name for a cat"}];
const a=await c.chat.completions.create({model:"model-X",temperature:0,messages});
const b=await c.chat.completions.create({model:"model-Y",temperature:1.5,max_tokens:5,messages});
console.log("upstream calls:",upstream,"| A:",a.choices[0].message.content,"| B:",b.choices[0].message.content);
process.exit(0);
