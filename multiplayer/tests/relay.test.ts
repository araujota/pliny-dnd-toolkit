/// <reference types="vite/client" />
import {afterEach,beforeEach,describe,expect,it,vi} from "vitest";
import {convexTest} from "convex-test";
import schema from "../convex/schema";
import {internal} from "../convex/_generated/api";
const modules=import.meta.glob("../convex/**/*.{ts,js}");
const roomId="test-room",hostHash="private-hash";
const makeTest=()=>convexTest(schema,modules);
type Test=ReturnType<typeof makeTest>;
const host=(t:Test,op:string,payload:Record<string,unknown>={}):Promise<any>=>t.mutation(internal.relay.host,{op,roomId,hostHash,payload});
const msg=(t:Test,from:number,id:number,text:string)=>t.mutation(internal.relay.telegram,{telegramId:String(from),chatId:String(from),updateId:String(id),text,date:Math.floor(Date.now()/1000)});
async function register(t:Test){
 return host(t,"register",{code:"PLINY23456",name:"Aulus",characterId:"pc-owner",revision:2});
}
async function join(t:Test,i:number,name:string){
 await msg(t,i,i*10,"/join PLINY23456");
 await msg(t,i,i*10+1,"I would like to play "+name);
 return host(t,"assign",{seatId:"tg:"+i,characterId:"pc-"+i,name,revision:3+i});
}
async function deliveries(t:Test,window:string){
 return t.run(async ctx=>(await ctx.db.query("deliveries").collect()).filter(r=>r.windowId===window&&r.kind==="status"));
}
describe("Telegram relay",()=>{
 beforeEach(()=>vi.useFakeTimers());
 afterEach(()=>vi.useRealTimers());
 it("keeps a solo owner's window frozen while guests join, then personalizes every readiness update",async()=>{
  const t=makeTest();
  await register(t);
  const first=await host(t,"open",{windowId:"solo",prompt:"What do you do?",required:["owner"],revision:3});
  expect(first.window.required.map((x:{id:string})=>x.id)).toEqual(["owner"]);
  await msg(t,1,10,"/join PLINY23456");
  await msg(t,1,11,"I want to play Charys");
  let s=await host(t,"status");
  expect(s.seats.at(-1).state).toBe("pending");expect(s.window.required.length).toBe(1);
  expect(await deliveries(t,"solo")).toHaveLength(0);
  await expect(host(t,"assign",{seatId:"tg:1",name:"Charys",characterId:"pc-1",revision:4})).rejects.toThrow("Assign after");
  await host(t,"ownerReply",{windowId:"solo",text:"I look around"});
  await host(t,"publish",{windowId:"solo",outcome:"You see a harbor.",revision:4});
  await host(t,"assign",{seatId:"tg:1",name:"Charys",characterId:"pc-1",revision:5});
  await join(t,2,"Zealander");await join(t,3,"Orniphius");
  s=await host(t,"open",{windowId:"party",prompt:"Choose your action.",required:["owner","tg:1","tg:2","tg:3"],revision:10});
  expect(s.window.waiting).toBe("Waiting on Charys, Zealander, Orniphius and You.");
  expect((await deliveries(t,"party")).find(r=>r.chatId==="1")?.text).toBe("Waiting on Aulus, Zealander, Orniphius and You.");
  s=await host(t,"ownerReply",{windowId:"party",text:"I inspect the inscription"});
  expect(s.window.waiting).toBe("Waiting on Charys, Zealander and Orniphius.");
  const latest=(await deliveries(t,"party")).filter(r=>r.chatId==="1").at(-1);
  expect(latest?.text).toBe("Waiting on Zealander, Orniphius and You.");
  await msg(t,1,101,"I search the room");
  s=await host(t,"status");expect(s.window.waiting).toBe("Waiting on Zealander and Orniphius.");
  expect((await deliveries(t,"party")).filter(r=>r.chatId==="2").at(-1)?.text).toBe("Waiting on Orniphius and You.");
  // Retried webhook must not advance readiness or wake the DM twice.
  expect(await msg(t,1,101,"Changed text")).toEqual({duplicate:true});
  expect((await host(t,"status")).window.version).toBe(2);
  await msg(t,2,102,"/pass");
  expect((await host(t,"status")).window.waiting).toBe("Waiting on Orniphius.");
  expect((await deliveries(t,"party")).filter(r=>r.chatId==="3").at(-1)?.text).toBe("Waiting on You.");
  await expect(host(t,"publish",{windowId:"party",outcome:"Premature narration",revision:11})).rejects.toThrow("not sealed");
  await msg(t,3,103,"I watch the door");
  s=await host(t,"status");
  expect(s.window.state).toBe("sealed");expect(s.window.responses.length).toBe(4);
  expect(s.window.responses.find((x:{seatId:string})=>x.seatId==="tg:2").text).toBe("PASS");
  expect((await deliveries(t,"party")).filter(r=>r.chatId==="3").at(-1)?.text).toBe("All players ready. Waiting for the DM.");
  await msg(t,3,104,"Late revised action");
  expect((await host(t,"status")).window.responses.find((x:{seatId:string})=>x.seatId==="tg:3").text).toBe("I watch the door");
  await host(t,"publish",{windowId:"party",outcome:"Committed outcome",revision:12});
  await host(t,"publish",{windowId:"party",outcome:"Committed outcome",revision:12});
  const output=await t.run(async ctx=>(await ctx.db.query("deliveries").collect()).filter(r=>r.text==="Committed outcome"));
  expect(output).toHaveLength(3);
 });
 it("deduplicates bindings, rejects room codes, wrong host, stale input and changed publication",async()=>{
  const t=makeTest();await register(t);
  expect(await t.mutation(internal.relay.host,{op:"register",roomId:"other",hostHash,payload:{code:"PLINY23456",name:"Other",characterId:"pc",revision:0}})).toEqual({collision:true});
  await expect(t.mutation(internal.relay.host,{op:"status",roomId,hostHash:"wrong",payload:{}})).rejects.toThrow("Forbidden");
  await join(t,1,"Charys");
  expect(await msg(t,1,99,"/join PLINY23456")).toMatchObject({duplicateSeat:true});
  expect((await host(t,"status")).seats.length).toBe(2);
  await host(t,"open",{windowId:"now",prompt:"Now",required:["owner","tg:1"],revision:9});
  await t.mutation(internal.relay.telegram,{telegramId:"1",chatId:"1",updateId:"old",text:"Old action",date:1});
  expect((await host(t,"status")).window.received).toEqual([]);
  await msg(t,1,100,"Ready");await host(t,"ownerReply",{windowId:"now",text:"PASS"});
  await host(t,"ownerReply",{windowId:"now",text:"PASS"}); // exact retry after seal
  await host(t,"publish",{windowId:"now",outcome:"Result",revision:10});
  await expect(host(t,"publish",{windowId:"now",outcome:"Changed",revision:10})).rejects.toThrow("Different publication");
 });
 it("edits the original Telegram waiting panel as later messages arrive",async()=>{
  const t=makeTest();await register(t);await join(t,1,"Charys");
  const calls:{method:string,body:any}[]=[];
  const token=process.env.TELEGRAM_BOT_TOKEN;process.env.TELEGRAM_BOT_TOKEN="fixture-not-a-real-token";
  const spy=vi.spyOn(globalThis,"fetch").mockImplementation(async(input,init)=>{
   const url=String(input),method=url.split("/").at(-1)!;
   calls.push({method,body:JSON.parse(String(init?.body))});
   return new Response(JSON.stringify({ok:true,result:{message_id:calls.length+100}}),{headers:{"Content-Type":"application/json"}});
  });
  try{
   await host(t,"open",{windowId:"edit",prompt:"Prompt",required:["owner","tg:1"],revision:6});
   await t.finishAllScheduledFunctions(()=>vi.runAllTimers());
   await host(t,"ownerReply",{windowId:"edit",text:"I act"});
   await t.finishAllScheduledFunctions(()=>vi.runAllTimers());
   const initial=calls.find(c=>c.body.text==="Waiting on Aulus and You.");
   expect(initial?.method).toBe("sendMessage");
   const edit=calls.find(c=>c.body.text==="Waiting on You.");
   expect(edit?.method).toBe("editMessageText");
   expect(edit?.body.message_id).toBe(calls.indexOf(initial!)+101);
  }finally{spy.mockRestore();if(token===undefined)delete process.env.TELEGRAM_BOT_TOKEN;else process.env.TELEGRAM_BOT_TOKEN=token}
 });
});

describe("guest walkthrough regressions",()=>{
 beforeEach(()=>vi.useFakeTimers());
 afterEach(()=>vi.useRealTimers());
 it("rejects a native Reply to the previous bot prompt after the next decision opens",async()=>{
  const t=makeTest();await register(t);await join(t,1,"Charys");
  await host(t,"open",{windowId:"old",prompt:"Old question",required:["owner","tg:1"],revision:5});
  await host(t,"ownerReply",{windowId:"old",text:"old owner decision"});
  await msg(t,1,500,"old decision");
  await host(t,"publish",{windowId:"old",outcome:"Old outcome",revision:6});
  await host(t,"open",{windowId:"new",prompt:"New question",required:["owner","tg:1"],revision:7});
  // Acknowledged Telegram bot message IDs from distinct windows.
  await t.run(async ctx=>{
   await ctx.db.insert("telegramMessages",{roomId,windowId:"old",chatId:"1",messageId:111});
   await ctx.db.insert("telegramMessages",{roomId,windowId:"new",chatId:"1",messageId:222});
  });
  const secret="fixture-verified-webhook";const prior=process.env.TELEGRAM_WEBHOOK_SECRET;process.env.TELEGRAM_WEBHOOK_SECRET=secret;
  try{
   const deliver=async(id:number,reply:number)=>t.fetch("/telegram",{method:"POST",headers:{"Content-Type":"application/json","X-Telegram-Bot-Api-Secret-Token":secret},body:JSON.stringify({update_id:id,message:{chat:{type:"private",id:1},from:{id:1,is_bot:false},text:"my response",date:Math.floor(Date.now()/1000),reply_to_message:{message_id:reply,from:{id:900,is_bot:true}}}})});
   expect((await deliver(501,111)).status).toBe(200);
   let status=await host(t,"status");expect(status.window.received).toEqual([]);
   expect((await deliveries(t,"new")).filter(r=>r.chatId==="1").at(-1)?.text).toBe("Waiting on Aulus and You.");
   expect((await deliver(502,999)).status).toBe(200);
   expect((await host(t,"status")).window.received).toEqual([]);
   expect((await deliver(503,222)).status).toBe(200);
   status=await host(t,"status");expect(status.window.received).toEqual(["tg:1"]);expect(status.window.waiting).toBe("Waiting on You.");
  }finally{if(prior===undefined)delete process.env.TELEGRAM_WEBHOOK_SECRET;else process.env.TELEGRAM_WEBHOOK_SECRET=prior}
 });
 it("lets a pending guest leave and join another room without promising active seat switching",async()=>{
  const t=makeTest();await register(t);
  const other="second-room";
  await t.mutation(internal.relay.host,{op:"register",roomId:other,hostHash,payload:{code:"SECOND2345",name:"Second owner",characterId:"owner-2",revision:1}});
  await msg(t,1,600,"/join PLINY23456");
  expect((await msg(t,1,601,"/join SECOND2345")).joined).toBe(false);
  expect(await msg(t,1,602,"/leave")).toEqual({left:true});
  expect((await msg(t,1,603,"/join SECOND2345")).joined).toBe(true);
  const second=await t.mutation(internal.relay.host,{op:"status",roomId:other,hostHash,payload:{}}) as any;
  expect(second.seats.at(-1).id).toBe("tg:1");
  expect((await host(t,"status")).seats.length).toBe(1);
  await t.mutation(internal.relay.host,{op:"assign",roomId:other,hostHash,payload:{seatId:"tg:1",characterId:"guest",name:"Charys",revision:2}});
  expect(await msg(t,1,604,"/leave")).toEqual({accepted:false});
  expect((await msg(t,1,605,"/join PLINY23456")).joined).toBe(false);
 });
});
