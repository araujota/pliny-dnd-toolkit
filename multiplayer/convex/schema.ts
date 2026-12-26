import {defineSchema, defineTable} from "convex/server";
import {v} from "convex/values";

export const seat = v.object({id:v.string(),name:v.string(),characterId:v.union(v.string(),v.null()),chatId:v.union(v.string(),v.null()),state:v.union(v.literal("pending"),v.literal("active")),proposal:v.string()});
export const required = v.object({id:v.string(),name:v.string(),characterId:v.string(),chatId:v.union(v.string(),v.null())});
export const response = v.object({seatId:v.string(),text:v.string()});
export default defineSchema({
  feedback:defineTable({reportId:v.string(),text:v.string(),submittedAt:v.number(),status:v.union(v.literal("new"),v.literal("reviewed"),v.literal("resolved"))}).index("by_reportId",["reportId"]).index("by_submittedAt",["submittedAt"]).index("by_status_and_submittedAt",["status","submittedAt"]),
  rooms:defineTable({roomId:v.string(),code:v.string(),hostHash:v.string(),seats:v.array(seat),current:v.union(v.string(),v.null()),revision:v.number()}).index("by_roomId",["roomId"]).index("by_code",["code"]),
  bindings:defineTable({telegramId:v.string(),roomId:v.string(),seatId:v.string()}).index("by_telegramId",["telegramId"]),
  windows:defineTable({roomId:v.string(),windowId:v.string(),baseRevision:v.number(),prompt:v.string(),required:v.array(required),responses:v.array(response),state:v.union(v.literal("collecting"),v.literal("sealed"),v.literal("published")),openedAt:v.number(),version:v.number(),outcome:v.union(v.string(),v.null()),finalRevision:v.union(v.number(),v.null())}).index("by_roomId_and_windowId",["roomId","windowId"]),
  updates:defineTable({updateId:v.string()}).index("by_updateId",["updateId"]),
  deliveries:defineTable({roomId:v.string(),windowId:v.string(),chatId:v.string(),text:v.string(),kind:v.union(v.literal("message"),v.literal("status")),state:v.union(v.literal("queued"),v.literal("sending"),v.literal("sent"),v.literal("failed")),attempts:v.number(),leaseUntil:v.number()}).index("by_state",["state"]),
  telegramMessages:defineTable({roomId:v.string(),windowId:v.string(),chatId:v.string(),messageId:v.number()}).index("by_chatId_and_messageId",["chatId","messageId"]),
  statusMessages:defineTable({roomId:v.string(),windowId:v.string(),chatId:v.string(),messageId:v.number()}).index("by_roomId_and_windowId_and_chatId",["roomId","windowId","chatId"]),
});
