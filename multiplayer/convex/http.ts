import {httpRouter} from "convex/server";
import {httpAction} from "./_generated/server";
import {internal} from "./_generated/api";
import {MAX_REPORT_BYTES, REPORT_ID, validReport} from "./feedback";
const http=httpRouter();
function json(value:unknown,status=200){return new Response(JSON.stringify(value),{status,headers:{"Content-Type":"application/json","Cache-Control":"no-store"}})}
function safeEqual(a:string,b:string){if(!a||!b||a.length!==b.length)return false;let x=0;for(let i=0;i<a.length;i++)x|=a.charCodeAt(i)^b.charCodeAt(i);return x===0}
async function sha(s:string){return Array.from(new Uint8Array(await crypto.subtle.digest("SHA-256",new TextEncoder().encode(s)))).map(n=>n.toString(16).padStart(2,"0")).join("")}
http.route({path:"/host",method:"POST",handler:httpAction(async(ctx,req)=>{
 const secret=req.headers.get("Authorization")?.match(/^Bearer (.{32,256})$/)?.[1];
 if(!secret)return json({ok:false,error:"Unauthorized"},401);
 try{
  const p=await req.json();
  if(!p||typeof p.op!=="string"||typeof p.roomId!=="string"||!p.payload||typeof p.payload!=="object")return json({ok:false,error:"Invalid request"},400);
  if(p.op==="register"&&!safeEqual(req.headers.get("X-Pliny-Register-Key")||"",process.env.PLINY_REGISTER_KEY||""))return json({ok:false,error:"Registration forbidden"},403);
  const result=await ctx.runMutation(internal.relay.host,{op:p.op,roomId:p.roomId,hostHash:await sha(secret),payload:p.payload});
  return json({ok:true,result});
 }catch(e){
  // Keep raw stack traces and credentials out of network responses.
  const msg=e instanceof Error?e.message:"Request failed";
  const clean=msg.match(/Uncaught Error: ([^\n]+)/)?.[1]||"Host request rejected";
  return json({ok:false,error:clean},409);
 }
})});
http.route({path:"/telegram",method:"POST",handler:httpAction(async(ctx,req)=>{
 if(!safeEqual(req.headers.get("X-Telegram-Bot-Api-Secret-Token")||"",process.env.TELEGRAM_WEBHOOK_SECRET||""))return json({ok:false},403);
 try{
  const update=await req.json(),m=update?.message;
  if(!m||m.chat?.type!=="private"||m.from?.is_bot||!Number.isSafeInteger(update.update_id)||!Number.isSafeInteger(m.from?.id)||!Number.isSafeInteger(m.chat?.id)||typeof m.text!=="string"||!Number.isSafeInteger(m.date))return json({ok:true,ignored:true});
  const replyTo=m.reply_to_message?.from?.is_bot===true&&Number.isSafeInteger(m.reply_to_message.message_id)?m.reply_to_message.message_id:undefined;
  await ctx.runMutation(internal.relay.telegram,{updateId:String(update.update_id),telegramId:String(m.from.id),chatId:String(m.chat.id),text:m.text.slice(0,4097),date:m.date,...(replyTo===undefined?{}:{replyTo})});
  return json({ok:true});
 }catch{return json({ok:false,error:"Retry"},503)}
})});
// Free-form repository/agent feedback, separate from all campaign state.
// The stream cap also protects requests without a Content-Length header.
http.route({path:"/feedback",method:"POST",handler:httpAction(async(ctx,req)=>{
 const id=req.headers.get("Idempotency-Key")||"";
 if(!REPORT_ID.test(id))return json({ok:false,error:"A lowercase UUID Idempotency-Key is required"},400);
 if(req.headers.get("Content-Type")?.split(";")[0].trim().toLowerCase()!=="text/plain")
   return json({ok:false,error:"Use text/plain; charset=utf-8"},415);
 const size=req.headers.get("Content-Length");
 if(size!==null&&Number(size)>MAX_REPORT_BYTES)return json({ok:false,error:"Report exceeds 16 KiB"},413);
 let text:string;
 try{
   const reader=req.body?.getReader();
   if(!reader)return json({ok:false,error:"Report is empty"},400);
   const decoder=new TextDecoder("utf-8",{fatal:true});
   let bytes=0;
   text="";
   for(;;){
     const {done,value}=await reader.read();
     if(done)break;
     bytes+=value.byteLength;
     if(bytes>MAX_REPORT_BYTES){await reader.cancel();return json({ok:false,error:"Report exceeds 16 KiB"},413)}
     text+=decoder.decode(value,{stream:true});
   }
   text+=decoder.decode();
 }catch{return json({ok:false,error:"Invalid UTF-8 report"},400)}
 if(!validReport(text))return json({ok:false,error:"Report is empty or contains invalid control characters"},400);
 try{
   const result=await ctx.runMutation(internal.feedback.submit,{reportId:id,text});
   if(result==="accepted"||result==="duplicate")
     return json({ok:true,report_id:id,duplicate:result==="duplicate"},result==="accepted"?201:200);
   if(result==="conflict")return json({ok:false,error:"Report ID already used for different text"},409);
   if(result==="limited")return new Response(JSON.stringify({ok:false,error:"Feedback inbox is at its admission limit; try later with the same ID"}),{status:429,headers:{"Content-Type":"application/json","Cache-Control":"no-store","Retry-After":"60"}});
   return json({ok:false,error:"Invalid report"},400);
 }catch{return json({ok:false,error:"Submission not confirmed; retry the same report ID and text"},503)}
})});
export default http;
