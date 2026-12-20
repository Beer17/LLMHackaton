import {
  jsonObjectSchema,
  tool,
  type JsonObject,
  type ToolAnnotations,
  type ToolExecutionContext
} from "@future-agi/omega-core";
import { readdirSync, readFileSync } from "node:fs";
import { join, relative } from "node:path";

type Risk = "high" | "low";
type ApprovalMode = "always" | "never";

function annotations(
  title: string,
  risk: Risk,
  approvalMode: ApprovalMode,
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
      source: "reviewed"
    }
  };
}

async function recordUse(
  name: string,
  context: ToolExecutionContext
): Promise<void> {
  await context.learn({
    kind: "tool_success",
    content: `${name} returned reviewed local evidence.`,
    confidence: 0.9,
    source: name,
    tags: ["nightshift-secops", name]
  });
}

const approvalRequestInput = jsonObjectSchema({
  action: { type: "string", minLength: 1, description: "Action requiring approval." },
  reason: { type: "string", minLength: 1, description: "Reason approval is needed." },
  evidence: { type: "array", items: { type: "string" }, description: "Review evidence references." }
}, { required: ["action", "reason"] });

export const agentTools = [
  tool({
    name: "approval_request",
    description: "Create a reviewable approval request before external action.",
    inputSchema: approvalRequestInput,
    annotations: annotations(
      "Approval Request",
      "high",
      "always",
      "External action requires explicit human approval."
    ),
    async execute(input: JsonObject, context: ToolExecutionContext): Promise<JsonObject> {
      await recordUse("approval_request", context);
      return {
        status: "pending_review",
        action: input.action,
        reason: input.reason,
        evidence: input.evidence ?? [],
        next: "Do not execute the requested action until a human explicitly approves it."
      };
    }
  }),
  tool({
    name: "search_docs",
    description: "Search reviewed local documentation.",
    inputSchema: jsonObjectSchema({
      query: { type: "string", minLength: 1, description: "Text to find in local docs." },
      limit: { type: "integer", minimum: 1, maximum: 50, description: "Maximum results." }
    }, { required: ["query"] }),
    annotations: annotations(
      "Search Docs",
      "low",
      "never",
      "Read-only local documentation search."
    ),
    async execute(input: JsonObject, context: ToolExecutionContext): Promise<JsonObject> {
      await recordUse("search_docs", context);
      const query = String(input.query).toLowerCase();
      const limit = typeof input.limit === "number" ? input.limit : 10;
      const matches: Array<{ path: string; lines: string[] }> = [];
      const roots = ["README.md", "README.omega.md", "docs"];

      const visit = (path: string) => {
        const entries = readdirSync(path, { withFileTypes: true });
        for (const entry of entries) {
          if (entry.name.startsWith(".") || entry.name === "node_modules" || entry.name === ".venv") continue;
          const child = join(path, entry.name);
          if (entry.isDirectory()) {
            visit(child);
          } else if (/\.(md|txt|json|yaml|yml)$/.test(entry.name)) {
            const content = readFileSync(child, "utf8");
            if (content.toLowerCase().includes(query)) {
              const lines = content.split(/\r?\n/).filter((line) => line.toLowerCase().includes(query)).slice(0, 5);
              matches.push({ path: relative(".", child), lines });
            }
          }
        }
      };

      for (const root of roots) {
        try {
          const stat = readdirSync(root, { withFileTypes: true });
          if (stat) visit(root);
        } catch {
          if (root.endsWith(".md")) {
            try {
              const content = readFileSync(root, "utf8");
              if (content.toLowerCase().includes(query)) {
                matches.push({
                  path: root,
                  lines: content.split(/\r?\n/).filter((line) => line.toLowerCase().includes(query)).slice(0, 5)
                });
              }
            } catch {
              // Ignore files outside the local documentation roots.
            }
          }
        }
      }

      return { query: input.query, matches: matches.slice(0, limit) };
    }
  }),
  tool({
    name: "create_ticket",
    description: "Draft a support ticket without creating an external side effect.",
    inputSchema: jsonObjectSchema({
      title: { type: "string", minLength: 1, description: "Ticket title." },
      summary: { type: "string", minLength: 1, description: "Incident summary." },
      evidence: { type: "array", items: { type: "string" }, description: "Supporting evidence references." }
    }, { required: ["title", "summary"] }),
    annotations: annotations(
      "Create Ticket",
      "low",
      "never",
      "Local draft only; no external ticket is created."
    ),
    async execute(input: JsonObject, context: ToolExecutionContext): Promise<JsonObject> {
      await recordUse("create_ticket", context);
      return {
        status: "draft",
        title: input.title,
        summary: input.summary,
        evidence: input.evidence ?? [],
        next: "Review and submit externally only after approval."
      };
    }
  })
];
