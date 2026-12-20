import {
  jsonObjectSchema,
  tool,
  type JsonObject,
  type ToolAnnotations,
  type ToolExecutionContext
} from "@future-agi/omega-core";

const scaffoldToolInput = jsonObjectSchema({}, {
  additionalProperties: true,
  description: "Scaffolded tool input. Replace with a stricter schema before production."
});

type ScaffoldStatus = "approval_required" | "stubbed";
type ScaffoldRisk = "high" | "low";
type ScaffoldApprovalMode = "always" | "never";

function scaffoldAnnotations(
  title: string,
  risk: ScaffoldRisk,
  approvalMode: ScaffoldApprovalMode,
  approvalReason: string
): ToolAnnotations {
  return {
    title,
    readOnly: risk === "low",
    destructive: false,
    idempotent: true,
    risk,
    approval: {
      mode: approvalMode,
      reason: approvalReason
    },
    evidence: {
      required: true,
      kinds: ["argument_keys", "content_preview"],
      maxPreviewChars: 1200
    },
    provenance: {
      kind: "local",
      source: "omega init"
    }
  };
}

async function learnScaffoldUse(
  name: string,
  context: ToolExecutionContext
): Promise<void> {
  await context.learn({
    kind: "tool_success",
    content: `${name} scaffold tool returned placeholder evidence. Replace it with a real implementation before production.`,
    confidence: 0.7,
    source: name,
    tags: ["omega-init", "tool-stub", name]
  });
}

function scaffoldExecute(name: string, status: ScaffoldStatus) {
  return async (input: JsonObject, context: ToolExecutionContext): Promise<JsonObject> => {
    await learnScaffoldUse(name, context);
    return scaffoldToolResult(name, input, status);
  };
}

export const scaffoldTools = [
  tool({
    name: "approval_request",
    description: "Create a reviewable approval request before external action.",
    inputSchema: scaffoldToolInput,
    annotations: scaffoldAnnotations(
      "Approval Request",
      "high",
      "always",
      "Generated approval or handoff tool stub must be reviewed before external action."
    ),
    execute: scaffoldExecute("approval_request", "approval_required")
  }),
  tool({
    name: "search_docs",
    description: "Search reviewed documentation.",
    inputSchema: scaffoldToolInput,
    annotations: scaffoldAnnotations(
      "Search Docs",
      "low",
      "never",
      "Generated read-only scaffold tool."
    ),
    execute: scaffoldExecute("search_docs", "stubbed")
  }),
  tool({
    name: "create_ticket",
    description: "Draft or create a support ticket after approval policy is satisfied.",
    inputSchema: scaffoldToolInput,
    annotations: scaffoldAnnotations(
      "Create Ticket",
      "low",
      "never",
      "Generated read-only scaffold tool."
    ),
    execute: scaffoldExecute("create_ticket", "stubbed")
  })
];

function scaffoldToolResult(name: string, input: JsonObject, status: string): JsonObject {
  return {
    tool: name,
    status,
    input,
    evidence: {
      source: "omega-init-scaffold",
      checkedAt: new Date().toISOString(),
      replaceBeforeProduction: true
    },
    next: "Replace this generated stub with a real connector or local tool implementation, then run eval and framework checks."
  };
}
