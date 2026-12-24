import { v } from "convex/values";
import { internalMutation } from "./_generated/server";
import { internal } from "./_generated/api";
import type { MutationCtx } from "./_generated/server";
import type { Doc } from "./_generated/dataModel";

const fail=(s:string):never=>{throw new Error(s)};
function str(x:unknown,label:string,limit=200):string {if(typeof x!=="string"||!x.trim()||x.length>limit)fail("Invalid "+label);return x as string}
function rev(x:unknown):number {if(typeof x!=="number"||!Number.isSafeInteger(x)||x<0)fail("Invalid revision");return x as number}
function record(x:unknown):Record<string,unknown>{if(!x||typeof x!=="object"||Array.isArray(x))fail("Invalid payload");return x as Record<string,unknown>}
const same=(a:unknown,b:unknown)=>JSON.stringify(a)===JSON.stringify(b);
const roomBy=async(ctx:MutationCtx,id:string)=>ctx.db.query("rooms").withIndex("by_roomId",q=>q.eq("roomId",id)).unique();
const windowBy=async(ctx:MutationCtx,id:string,w:string)=>ctx.db.query("windows").withIndex("by_roomId_and_windowId",q=>q.eq("roomId",id).eq("windowId",w)).unique();
function joinNames(names:string[]):string {return names.length<2?names[0]||"":names.length===2?names.join(" and "):names.slice(0,-1).join(", ") + " and "+names.at(-1)}
export function waiting(w:Pick<Doc<"windows">,"required"|"responses"|"state">,viewer:string):string {
 if(w.state==="published")return "Turn resolved.";
 if(w.state==="sealed")return "All players ready. Waiting for the DM.";
 const remaining=w.required.filter(s=>!w.responses.some(r=>r.seatId===s.id));
 const names=remaining.filter(s=>s.id!==viewer).map(s=>s.name);
 if(remaining.some(s=>s.id===viewer))names.push("You");
 return "Waiting on "+joinNames(names)+".";
}
async function queue(ctx:MutationCtx,roomId:string,windowId:string,chatId:string,text:string,kind:"message"|"status"){
 await ctx.db.insert("deliveries",{roomId,windowId,chatId,text,kind,state:"queued",attempts:0,leaseUntil:0});
 await ctx.scheduler.runAfter(0,internal.delivery.drain,{});
}
async function fanout(ctx:MutationCtx,r:Doc<"rooms">,w:Doc<"windows">,prompt=false){
 for(const s of r.seats.filter(s=>s.state==="active"&&s.chatId)){
  if(prompt)await queue(ctx,r.roomId,w.windowId,s.chatId!,w.prompt,"message");
  // In multiplayer combat a decision can involve just one seat. Still show
  // everyone the relevant waiting status. A one-player lobby is silent.
  if(r.seats.filter(x=>x.state==="active").length>1)await queue(ctx,r.roomId,w.windowId,s.chatId!,waiting(w,s.id),"status");
 }
}
function view(r:Doc<"rooms">,w:Doc<"windows">|null){
 return {roomId:r.roomId,code:r.code,seats:r.seats.map(({chatId,...s})=>s),revision:r.revision,window:w?{
  windowId:w.windowId,baseRevision:w.baseRevision,prompt:w.prompt,state:w.state,
  required:w.required.map(({chatId,...s})=>s),responses:w.state==="collecting"?[]:w.responses,
  received:w.responses.map(s=>s.seatId),version:w.version,waiting:waiting(w,"owner"),finalRevision:w.finalRevision,outcome:w.outcome
 }:null};
}
async function respond(ctx:MutationCtx,r:Doc<"rooms">,w:Doc<"windows">,seatId:string,text:string){
 if(w.state!=="collecting")fail("This decision is already sealed");
 if(!w.required.some(s=>s.id===seatId))fail("This character is not awaited for this decision");
 const responses=w.responses.filter(x=>x.seatId!==seatId).concat({seatId,text:str(text,"intention",4000)});
 const state=responses.length===w.required.length?"sealed" as const:"collecting" as const;
 const next={...w,responses,state,version:w.version+1};
 await ctx.db.patch(w._id,{responses,state,version:next.version});
 await fanout(ctx,r,next);
 return view(r,next);
}
export const host=internalMutation({
 args:{op:v.string(),roomId:v.string(),hostHash:v.string(),payload:v.any()},
 returns:v.any(),
 handler:async(ctx,a)=>{
 const p=record(a.payload), id=str(a.roomId,"room ID"), hash=str(a.hostHash,"credential hash");
 let r=await roomBy(ctx,id);
 if(a.op==="register"){
  if(r){if(r.hostHash!==hash)fail("Forbidden");return view(r,r.current?await windowBy(ctx,id,r.current):null)}
  const code=str(p.code,"join code").toUpperCase();
  if(!/^[A-Z2-9]{10}$/.test(code))fail("Invalid join code");
  if(await ctx.db.query("rooms").withIndex("by_code",q=>q.eq("code",code)).unique())return {collision:true};
  const ri=await ctx.db.insert("rooms",{roomId:id,code,hostHash:hash,seats:[{id:"owner",name:str(p.name,"character name"),characterId:str(p.characterId,"character ID"),chatId:null,state:"active",proposal:""}],current:null,revision:rev(p.revision)});
  return view((await ctx.db.get(ri))!,null);
 }
 if(!r||r.hostHash!==hash)fail("Forbidden");
 const room=r!;
 let w=room.current?await windowBy(ctx,id,room.current):null;
 switch(a.op){
 case "status":return view(room,w);
 case "assign":{
  const seatId=str(p.seatId,"seat ID"),characterId=str(p.characterId,"character ID"),name=str(p.name,"character name");
  const s=room.seats.find(s=>s.id===seatId);if(!s)fail("Unknown seat");
  if(s!.state==="active"){if(s!.characterId!==characterId||s!.name!==name)fail("Seat already assigned");return view(room,w)}
  if(room.seats.some(x=>x.characterId===characterId))fail("Character already assigned");
  if(room.seats.filter(x=>x.state==="active").length>=6)fail("Party full");
  if(w&&w.state!=="published")fail("Assign after current decision is published");
  const revision=rev(p.revision);if(revision<room.revision)fail("Stale host revision");
  const seats=room.seats.map(x=>x.id===seatId?{...x,name,characterId,state:"active" as const}:x);
  await ctx.db.patch(room._id,{seats,revision});
  return view({...room,seats,revision},w);
 }
 case "open":{
  const windowId=str(p.windowId,"window ID"),prompt=str(p.prompt,"prompt",8000),baseRevision=rev(p.revision);
  if(!Array.isArray(p.required)||p.required.length<1||p.required.length>6||new Set(p.required).size!==p.required.length)fail("Invalid required seats");
  const required=(p.required as unknown[]).map(s=>{
    const seat=room.seats.find(x=>x.id===s&&x.state==="active");
    if(!seat||!seat.characterId)fail("Unknown active seat");
    return {id:seat!.id,name:seat!.name,characterId:seat!.characterId!,chatId:seat!.chatId}
  });
  const existing=await windowBy(ctx,id,windowId);
  if(existing){if(existing.baseRevision!==baseRevision||existing.prompt!==prompt||!same(existing.required,required))fail("Window key conflict");return view(room,existing)}
  if(w&&w.state!=="published")fail("Current turn unresolved");
  if(baseRevision<room.revision)fail("Stale host revision");
  const wid=await ctx.db.insert("windows",{roomId:id,windowId,baseRevision,prompt,required,responses:[],state:"collecting",openedAt:Date.now(),version:0,outcome:null,finalRevision:null});
  const updated={...room,current:windowId,revision:baseRevision};
  await ctx.db.patch(room._id,{current:windowId,revision:baseRevision});
  const created=(await ctx.db.get(wid))!;await fanout(ctx,updated,created,true);
  return view(updated,created);
 }
 case "ownerReply":{
  if(!w||w.windowId!==p.windowId)fail("Stale window");
  const text=str(p.text,"intention",4000);
  if(w!.responses.some(r=>r.seatId==="owner"&&r.text===text))return view(room,w);
  return respond(ctx,room,w!,"owner",text);
 }
 case "publish":{
  if(!w||w.windowId!==p.windowId)fail("Stale window");
  const current=w!, outcome=str(p.outcome,"committed narration",16000), finalRevision=rev(p.revision);
  if(current.state==="published"){if(current.finalRevision!==finalRevision||current.outcome!==outcome)fail("Different publication");return view(room,current)}
  if(current.state!=="sealed"||finalRevision<=current.baseRevision)fail("Turn not sealed or no committed progress");
  const next={...current,state:"published" as const,outcome,finalRevision};
  await ctx.db.patch(current._id,{state:"published",outcome,finalRevision});await ctx.db.patch(room._id,{revision:finalRevision});
  for(const s of room.seats.filter(x=>x.state==="active"&&x.chatId)){
   await queue(ctx,id,current.windowId,s.chatId!,"Turn resolved.","status");
   await queue(ctx,id,current.windowId,s.chatId!,outcome,"message");
  }
  return view({...room,revision:finalRevision},next);
 }
 default:fail("Unknown host operation");
 }
 }});

export const telegram=internalMutation({
 args:{updateId:v.string(),telegramId:v.string(),chatId:v.string(),text:v.string(),date:v.number(),replyTo:v.optional(v.number())},
 returns:v.any(),
 handler:async(ctx,a)=>{
 if(await ctx.db.query("updates").withIndex("by_updateId",q=>q.eq("updateId",a.updateId)).unique())return {duplicate:true};
 await ctx.db.insert("updates",{updateId:a.updateId});
 const binding=await ctx.db.query("bindings").withIndex("by_telegramId",q=>q.eq("telegramId",a.telegramId)).unique();
 const text=a.text.trim(), join=/^\/(?:join|start)\s+([A-Z2-9]{10})$/i.exec(text);
 if(join){
  const room=await ctx.db.query("rooms").withIndex("by_code",q=>q.eq("code",join[1].toUpperCase())).unique();
  if(!room){await queue(ctx,"","",a.chatId,"Invalid invitation code.","message");return {joined:false}}
  if(binding){
   if(binding.roomId!==room.roomId){await queue(ctx,"","",a.chatId,"You already have a seat in another campaign. If it is still pending, /leave it first. Switching an active seat is not supported yet.","message");return {joined:false}}
   await queue(ctx,room.roomId,"",a.chatId,"You already have a seat in this campaign.","message");return {joined:true,duplicateSeat:true}
  }
  if(room.seats.length>=12){await queue(ctx,room.roomId,"",a.chatId,"The lobby is full.","message");return {joined:false}}
  const id="tg:"+a.telegramId;
  await ctx.db.insert("bindings",{telegramId:a.telegramId,roomId:room.roomId,seatId:id});
  await ctx.db.patch(room._id,{seats:room.seats.concat({id,name:"Pending player",characterId:null,chatId:a.chatId,state:"pending",proposal:""})});
  await queue(ctx,room.roomId,"",a.chatId,"Joined the lobby. Tell the DM what character you'd like to play. Your seat activates at a safe checkpoint.","message");
  return {joined:true,seatId:id};
 }
 if(!binding){await queue(ctx,"","",a.chatId,"Use /join followed by your invitation code.","message");return {accepted:false}}
 const r=await roomBy(ctx,binding.roomId);if(!r)return {accepted:false};
 const seat=r.seats.find(s=>s.id===binding.seatId);
 if(!seat||seat.chatId!==a.chatId)return {accepted:false};
 if(text==="/leave"){
  if(seat.state!=="pending"){
   await queue(ctx,r.roomId,"",a.chatId,"This seat is active. Leaving an active party is not supported yet; speak with the DM.","message");return {accepted:false};
  }
  await ctx.db.delete(binding._id);
  await ctx.db.patch(r._id,{seats:r.seats.filter(s=>s.id!==seat.id)});
  await queue(ctx,r.roomId,"",a.chatId,"You left the pending lobby. You can now /join another campaign.","message");return {left:true};
 }
 if(seat.state==="pending"){
  const proposal=text.slice(0,4000);
  await ctx.db.patch(r._id,{seats:r.seats.map(s=>s.id===seat.id?{...s,proposal}:s)});
  await queue(ctx,r.roomId,"",a.chatId,"Character request saved for the DM. You're not blocking the current turn.","message");return {pending:true};
 }
 const w=r.current?await windowBy(ctx,r.roomId,r.current):null;
 if(text==="/status"){await queue(ctx,r.roomId,w?.windowId||"",a.chatId,w?waiting(w,seat.id):"Waiting for the DM to open a decision.","message");return {status:true}}
 // A native Telegram Reply to an earlier bot prompt is not an intention
 // for the current window, even if it arrives after that window opened.
 if(a.replyTo!==undefined){
  const original=await ctx.db.query("telegramMessages").withIndex("by_chatId_and_messageId",q=>q.eq("chatId",a.chatId).eq("messageId",a.replyTo!)).unique();
  if(!w||!original||original.roomId!==r.roomId||original.windowId!==w.windowId){
   await queue(ctx,r.roomId,w?.windowId||"",a.chatId,"That reply is to an old or unknown bot message. Reply to the current prompt, or send your current action as plain text.","message");return {accepted:false,staleReply:true};
  }
 }
 if(!w||w.state!=="collecting"||!w.required.some(s=>s.id===seat.id)||a.date*1000+999<w.openedAt){
  await queue(ctx,r.roomId,w?.windowId||"",a.chatId,"No open decision for your character. Wait for the DM's next prompt.","message");return {accepted:false};
 }
 if(!text||text.length>4000||(text.startsWith("/")&&text!=="/pass")){await queue(ctx,r.roomId,w.windowId,a.chatId,"Send your action as text, or /pass.","message");return {accepted:false}}
 await respond(ctx,r,w,seat.id,text==="/pass"?"PASS":text);return {accepted:true};
 }});
