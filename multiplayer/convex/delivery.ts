import { v } from "convex/values";
import { internalAction,internalMutation } from "./_generated/server";
import { internal } from "./_generated/api";
import type { Doc } from "./_generated/dataModel";

// Durable ordered outbox. One global sending lease is sufficient for the
// small service. If the action dies, a scheduled watchdog reclaims it.
export const claim=internalMutation({args:{},returns:v.any(),handler:async(ctx)=>{
 const sending=await ctx.db.query("deliveries").withIndex("by_state",q=>q.eq("state","sending")).first();
 const now=Date.now();
 if(sending&&sending.leaseUntil>now)return null;
 const row=sending||await ctx.db.query("deliveries").withIndex("by_state",q=>q.eq("state","queued")).first();
 if(!row)return null;
 const attempts=row.attempts+1;
 await ctx.db.patch(row._id,{state:"sending",attempts,leaseUntil:now+90000});
 await ctx.scheduler.runAfter(91000,internal.delivery.drain,{});
 const status=row.kind==="status"?await ctx.db.query("statusMessages").withIndex("by_roomId_and_windowId_and_chatId",q=>q.eq("roomId",row.roomId).eq("windowId",row.windowId).eq("chatId",row.chatId)).unique():null;
 return {...row,attempts,messageId:status?.messageId??null};
}});
export const complete=internalMutation({args:{id:v.id("deliveries"),attempt:v.number(),messageId:v.union(v.number(),v.null()),ok:v.boolean()},returns:v.null(),handler:async(ctx,a)=>{
 const row=await ctx.db.get(a.id);if(!row||row.state!=="sending"||row.attempts!==a.attempt)return null;
 if(a.ok&&row.windowId&&a.messageId!==null){
  const previous=await ctx.db.query("telegramMessages").withIndex("by_chatId_and_messageId",q=>q.eq("chatId",row.chatId).eq("messageId",a.messageId!)).unique();
  if(!previous)await ctx.db.insert("telegramMessages",{roomId:row.roomId,windowId:row.windowId,chatId:row.chatId,messageId:a.messageId});
 }
 if(a.ok&&row.kind==="status"&&a.messageId!==null){
  const old=await ctx.db.query("statusMessages").withIndex("by_roomId_and_windowId_and_chatId",q=>q.eq("roomId",row.roomId).eq("windowId",row.windowId).eq("chatId",row.chatId)).unique();
  if(old)await ctx.db.patch(old._id,{messageId:a.messageId});else await ctx.db.insert("statusMessages",{roomId:row.roomId,windowId:row.windowId,chatId:row.chatId,messageId:a.messageId});
 }
 await ctx.db.patch(row._id,{state:a.ok?"sent":row.attempts>=3?"failed":"queued",leaseUntil:0});
 await ctx.scheduler.runAfter(a.ok?0:2000,internal.delivery.drain,{});
 return null;
}});
type Job=Doc<"deliveries">&{messageId:number|null};
export const drain=internalAction({args:{},returns:v.null(),handler:async(ctx)=>{
 const job:Job|null=await ctx.runMutation(internal.delivery.claim,{});
 if(!job)return null;
 let messageId=job.messageId,ok=false;
 try{
  const token=process.env.TELEGRAM_BOT_TOKEN;
  if(!token)throw new Error("Telegram bot is not configured");
  const send=async(method:string,body:Record<string,unknown>)=>{
   const res=await fetch("https://api.telegram.org/bot"+token+"/"+method,{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(body),signal:AbortSignal.timeout(15000)});
   return await res.json() as {ok:boolean,result?:{message_id:number},description?:string};
  };
  if(job.kind==="status"&&messageId!==null){
   const r=await send("editMessageText",{chat_id:job.chatId,message_id:messageId,text:job.text});
   if(r.ok||r.description?.includes("message is not modified"))ok=true;
   else if(r.description?.includes("message to edit not found")||r.description?.includes("message can't be edited"))messageId=null;
   else throw new Error("Telegram edit failed");
  }
  if(!ok){
   // Split by Unicode code points without Telegram formatting; guest text
   // cannot inject markup. Plain-text narrative is the only forwarded data.
   const chars=Array.from(job.text);
   for(let i=0;i<chars.length;i+=3900){
    const r=await send("sendMessage",{chat_id:job.chatId,text:chars.slice(i,i+3900).join("")});
    if(!r.ok||!r.result)throw new Error("Telegram send failed");
    messageId=r.result.message_id;
   }
   ok=true;
  }
 }catch{/* no secrets or player text in logs; durable failed queue records */}
 await ctx.runMutation(internal.delivery.complete,{id:job._id,attempt:job.attempts,messageId,ok});
 return null;
}});
