import { defineSkill } from "@future-agi/omega-core";

export const agentSkills = [
  defineSkill({
    name: "approval-aware-execution",
    version: "1.0.0",
    description: "Require review and explicit approval before external or policy-sensitive actions.",
    instructions: "Convert requests into explicit plans, cite local evidence, use only declared tools, and create approval requests before risky or external actions. Do not claim that an external action or ticket was completed when only a local draft or pending approval exists.",
    metadata: { source: "reviewed", preview: false }
  })
];
