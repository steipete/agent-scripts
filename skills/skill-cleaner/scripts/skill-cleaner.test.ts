import assert from "node:assert/strict";
import { execFileSync } from "node:child_process";
import { fileURLToPath } from "node:url";
import fs from "node:fs";
import os from "node:os";
import path from "node:path";
import test from "node:test";

import {
  compactDescription,
  discoverRoots,
  parseLiveSkillsPrompt,
  plainLogSkillReads,
  referencedSkillPaths,
  usageEvidence,
} from "./skill-cleaner.ts";

test("limits root discovery to explicitly supplied roots", (context) => {
  const temp = fs.mkdtempSync(path.join(os.tmpdir(), "skill-cleaner-roots-"));
  context.after(() => fs.rmSync(temp, { recursive: true, force: true }));
  const defaultRoots = [
    path.join(temp, ".codex/skills"),
    path.join(temp, ".codex/plugins/cache"),
    path.join(temp, "Projects/agent-scripts/skills"),
    path.join(temp, "Projects/demo/.agents/skills"),
  ];
  const isolatedRoot = path.join(temp, "isolated/skills");
  for (const root of [...defaultRoots, isolatedRoot]) fs.mkdirSync(root, { recursive: true });

  assert.deepEqual(discoverRoots(temp, [isolatedRoot], true), [isolatedRoot]);
  assert.deepEqual(
    discoverRoots(temp, [isolatedRoot], false),
    [...defaultRoots, isolatedRoot].sort(),
  );
});

test("parses Codex skill roots and model-visible lines", () => {
  const raw = JSON.stringify([
    {
      role: "developer",
      content: [{
        type: "input_text",
        text: `<skills_instructions>
## Skills
### Skill roots
- \`r0\` = \`/tmp/skills\`
### Available skills
- demo: Demo work. (file: r0/demo/SKILL.md)
### How to use skills
</skills_instructions>`,
      }],
    },
  ]);

  const parsed = parseLiveSkillsPrompt(raw);
  assert.equal(parsed.roots.get("r0"), "/tmp/skills");
  assert.deepEqual(parsed.skillLines, [
    "- demo: Demo work. (file: r0/demo/SKILL.md)",
  ]);
});

test("compacts prose into a readable trigger phrase", () => {
  const compact = compactDescription(
    "Use this skill when the user wants to inspect calendars, compare availability, review conflicts, and schedule a meeting with timezone-aware details.",
    90,
  );
  assert.equal(
    compact,
    "inspect calendars, compare availability, review conflicts, and schedule a meeting with...",
  );
  assert.ok(compact.length <= 90);
  assert.doesNotMatch(compact, /audit, clean, verify/);
});

test("extracts user evidence without counting developer prompt listings", () => {
  assert.deepEqual(
    usageEvidence({ session_id: "abc", text: "use $skill-cleaner", ts: 123 }),
    { userText: "use $skill-cleaner" },
  );
  assert.deepEqual(
    usageEvidence({
      type: "response_item",
      payload: {
        type: "function_call",
        arguments: "{\"cmd\":\"cat /tmp/skills/demo/SKILL.md\"}",
      },
    }),
    { callArgs: "{\"cmd\":\"cat /tmp/skills/demo/SKILL.md\"}" },
  );
  assert.deepEqual(
    usageEvidence({
      type: "response_item",
      payload: { type: "message", role: "developer", content: ["$skill-cleaner"] },
    }),
    {},
  );
});

test("resolves relative skill reads from function-call workdirs", () => {
  assert.deepEqual(
    referencedSkillPaths(JSON.stringify({
      cmd: "cat skills/demo/SKILL.md",
      workdir: "/tmp/repo",
    })),
    ["/tmp/repo/skills/demo/SKILL.md"],
  );
});

test("counts command-like plain-log reads but ignores rendered listings", () => {
  assert.deepEqual(
    plainLogSkillReads([
      "cat skills/demo/SKILL.md",
      "- other: description (file: /tmp/skills/other/SKILL.md)",
    ].join("\n")),
    ["demo"],
  );
});

test("the CLI uses the requested UTF-8 byte cost for full, minimum and truncated lines", (t) => {
  const home = fs.mkdtempSync(path.join(os.tmpdir(), "skill-cost-"));
  t.after(() => fs.rmSync(home, {recursive: true, force: true}));
  const file = path.join(home, "SKILL.md");
  const description = "AB🍋".repeat(12);
  fs.writeFileSync(file, `---\nname: example\ndescription: "${description}"\n---\n`);
  const lineCost = (value: string) =>
    Math.ceil(Buffer.byteLength(`- example:${value ? " " + value : ""} (file: ${file})\n`) / 2);
  const minimum = lineCost("");
  const budget = minimum + 5;
  const report = JSON.parse(execFileSync(process.execPath, [
    fileURLToPath(new URL("./skill-cleaner.ts", import.meta.url)),
    "--root-only", "--root", home, "--no-logs", "--json", "--chars-per-token", "2",
    "--budget-percent", "100", "--context-tokens", String(budget),
  ], { encoding: "utf8", env: { HOME: home, PATH: process.env.PATH } }));
  assert.equal(report.budget.minimumTokens, minimum);
  assert.equal(report.budget.unbudgetedFullTokens, lineCost(description));
  const prefix = [...description].slice(0, [...description].length - report.budget.truncatedDescriptionChars);
  assert.equal(report.budget.budgetedTokens, lineCost(prefix.join("")));
  assert.ok(report.budget.budgetedTokens <= budget);
  assert.ok(lineCost([...description].slice(0, prefix.length + 1).join("")) > budget);
});
