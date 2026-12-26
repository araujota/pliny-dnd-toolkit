/// <reference types="vite/client" />
import {afterEach,beforeEach,describe,expect,it,vi} from "vitest";
import {convexTest} from "convex-test";
import schema from "../convex/schema";
import {internal} from "../convex/_generated/api";
import {MAX_REPORT_BYTES,REPORTS_PER_DAY,REPORTS_PER_MINUTE} from "../convex/feedback";
const modules=import.meta.glob("../convex/**/*.{ts,js}");
const make=()=>convexTest(schema,modules);
type Test=ReturnType<typeof make>;
const id=(n:number)=>"00000000-0000-4000-8000-"+String(n).padStart(12,"0");
const send=(t:Test,n:number,body:BodyInit,extra:Record<string,string>={})=>t.fetch("/feedback",{method:"POST",headers:{"Content-Type":"text/plain; charset=utf-8","Idempotency-Key":id(n),...extra},body});
const rows=(t:Test)=>t.run(ctx=>ctx.db.query("feedback").collect());
describe("agent-only feedback HTTP intake",()=>{
 beforeEach(()=>{vi.useFakeTimers();vi.setSystemTime(new Date("2026-12-25T00:00:00Z"))});
 afterEach(()=>vi.useRealTimers());
 it("preserves freeform Unicode and line breaks without creating a room",async()=>{
  const t=make(), text="Feature: clearer choices\nExpected: λόγος — 𐅃\nObserved: no label.\n";
  let r=await send(t,1,text);
  expect(r.status).toBe(201);expect(await r.json()).toEqual({ok:true,report_id:id(1),duplicate:false});
  expect(await rows(t)).toMatchObject([{reportId:id(1),text,status:"new",submittedAt:Date.now()}]);
  r=await send(t,1,text);
  expect(r.status).toBe(200);expect(await r.json()).toEqual({ok:true,report_id:id(1),duplicate:true});
  expect((await send(t,1,text+"changed")).status).toBe(409);
  expect(await rows(t)).toHaveLength(1);
  expect(await t.run(ctx=>ctx.db.query("rooms").collect())).toHaveLength(0);
  expect(await t.run(ctx=>ctx.db.query("bindings").collect())).toHaveLength(0);
  expect((await t.fetch("/feedback",{method:"GET"})).status).toBeGreaterThanOrEqual(400);
 });
 it("rejects missing IDs, whitespace, bad media, binary controls, invalid UTF8 and over-limit bytes",async()=>{
  const t=make();
  expect((await send(t,1,"valid",{"Idempotency-Key":""})).status).toBe(400);
  expect((await send(t,2,"  \t\n")).status).toBe(400);
  expect((await send(t,3,"{}",{"Content-Type":"application/json"})).status).toBe(415);
  expect((await send(t,4,"bad\u0000text")).status).toBe(400);
  expect((await send(t,5,new Uint8Array([0xff,0xfe]))).status).toBe(400);
  expect((await send(t,6,"é".repeat(MAX_REPORT_BYTES/2+1))).status).toBe(413);
  expect((await send(t,7,"a",{"Content-Length":String(MAX_REPORT_BYTES+1)})).status).toBe(413);
  expect(await rows(t)).toHaveLength(0);
  expect((await send(t,8,"é".repeat(MAX_REPORT_BYTES/2))).status).toBe(201);
 });
 it("bounds new reports in rolling minute and day windows; repeats remain safe at capacity",async()=>{
  const t=make();
  for(let n=0;n<REPORTS_PER_DAY;n++){
   if(n>0&&n%REPORTS_PER_MINUTE===0)vi.setSystemTime(Date.now()+60_001);
   expect((await send(t,n,"report "+n)).status).toBe(201);
   if(n===REPORTS_PER_MINUTE-1){
    expect((await send(t,900,"overflow")).status).toBe(429);
    expect((await send(t,0,"report 0")).status).toBe(200);
    expect((await send(t,0,"changed body")).status).toBe(409);
   }
  }
  expect((await send(t,901,"daily overflow")).status).toBe(429);
  expect(await rows(t)).toHaveLength(REPORTS_PER_DAY);
  vi.setSystemTime(Date.now()+86_400_001);
  expect((await send(t,901,"daily overflow")).status).toBe(201);
 });
 it("defends the internal mutation from invalid callers",async()=>{
  const t=make();
  expect(await t.mutation(internal.feedback.submit,{reportId:"invalid",text:"valid"})).toBe("invalid");
  expect(await t.mutation(internal.feedback.submit,{reportId:id(1),text:" "})).toBe("invalid");
  expect(await rows(t)).toHaveLength(0);
 });
});
