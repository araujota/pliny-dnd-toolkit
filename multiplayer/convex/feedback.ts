import {v} from "convex/values";
import {internalMutation} from "./_generated/server";

export const MAX_REPORT_BYTES = 16 * 1024;
export const REPORTS_PER_MINUTE = 20;
export const REPORTS_PER_DAY = 250;
export const REPORT_ID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/;
export function validReport(text:string) {
  return !!text.trim() && new TextEncoder().encode(text).length <= MAX_REPORT_BYTES
    && !/[\u0000-\u0008\u000b\u000c\u000e-\u001f\u007f]/.test(text);
}

// Write-only public intake via HTTP. Never expose an anonymous read/list function.
// No campaign, account, invite, IP or credential is needed or stored.
export const submit = internalMutation({
  args: {reportId:v.string(), text:v.string()},
  returns: v.union(v.literal("accepted"),v.literal("duplicate"),v.literal("conflict"),v.literal("invalid"),v.literal("limited")),
  handler: async (ctx,{reportId,text}) => {
    if(!REPORT_ID.test(reportId)||!validReport(text)) return "invalid" as const;
    const existing = await ctx.db.query("feedback").withIndex("by_reportId",q=>q.eq("reportId",reportId)).unique();
    if(existing) return existing.text===text ? "duplicate" as const : "conflict" as const;
    const now=Date.now();
    // Global rolling admission limits protect persistence without collecting reporter identity.
    // Check and insert in one transaction so concurrent requests cannot exceed a limit.
    const minute=await ctx.db.query("feedback").withIndex("by_submittedAt",q=>q.gt("submittedAt",now-60_000)).take(REPORTS_PER_MINUTE);
    if(minute.length>=REPORTS_PER_MINUTE) return "limited" as const;
    const day=await ctx.db.query("feedback").withIndex("by_submittedAt",q=>q.gt("submittedAt",now-86_400_000)).take(REPORTS_PER_DAY);
    if(day.length>=REPORTS_PER_DAY) return "limited" as const;
    await ctx.db.insert("feedback",{reportId,text,submittedAt:now,status:"new"});
    return "accepted" as const;
  }
});
