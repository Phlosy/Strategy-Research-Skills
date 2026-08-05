#!/usr/bin/env node

"use strict";

const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const SKILLS = ["sr-create", "sr-research", "sr-experiment", "sr-freeze"];

const AGENTS = {
  codex: {
    aliases: ["openai"],
    user: () => path.join(process.env.CODEX_HOME || path.join(os.homedir(), ".codex"), "skills"),
    project: (cwd) => path.join(cwd, ".codex", "skills"),
  },
  claude: {
    aliases: ["claude-code"],
    user: () => path.join(process.env.CLAUDE_CONFIG_DIR || path.join(os.homedir(), ".claude"), "skills"),
    project: (cwd) => path.join(cwd, ".claude", "skills"),
  },
  cursor: {
    aliases: [],
    user: () => path.join(process.env.CURSOR_CONFIG_DIR || path.join(os.homedir(), ".cursor"), "skills"),
    project: (cwd) => path.join(cwd, ".cursor", "skills"),
  },
  gemini: {
    aliases: ["gemini-cli"],
    user: () => path.join(process.env.GEMINI_HOME || path.join(os.homedir(), ".gemini"), "skills"),
    project: (cwd) => path.join(cwd, ".gemini", "skills"),
  },
  generic: {
    aliases: ["agent", "agents"],
    user: () => path.join(process.env.AGENT_SKILLS_HOME || path.join(os.homedir(), ".agents"), "skills"),
    project: (cwd) => path.join(cwd, ".agents", "skills"),
  },
};

function usage() {
  return `Usage:
  strategy-research-skills install [options]
  strategy-research-skills targets [options]

Install the four SR Skills into an Agent's skill directory.

Options:
  --agent <name>       codex, claude, cursor, gemini, generic, or all (default: codex)
  --scope <scope>      user or project (default: user)
  --skill <name>       repeat or comma-separate a skill (default: all four)
  --target <path>      install directly into this skill directory
  --force              replace existing installed skill directories
  --dry-run            show changes without writing files
  -h, --help           show this help

Examples:
  npx strategy-research-skills install --agent codex
  npx strategy-research-skills install --agent claude --scope project
  npx strategy-research-skills install --target ./.agents/skills --skill sr-create
  npx github:Phlosy/Strategy-Research-Skills install --agent cursor
`;
}

function fail(message) {
  throw new Error(message);
}

function canonicalAgent(value) {
  if (value === "all") return "all";
  for (const [name, config] of Object.entries(AGENTS)) {
    if (value === name || config.aliases.includes(value)) return name;
  }
  fail(`Unknown agent "${value}". Choose: ${Object.keys(AGENTS).join(", ")}, or all.`);
}

function consumeValue(args, index, option) {
  const value = args[index + 1];
  if (!value || value.startsWith("-")) fail(`${option} requires a value.`);
  return value;
}

function parseArgs(argv) {
  const args = [...argv];
  const command = args.shift() || "help";
  const options = {
    agent: "codex",
    scope: "user",
    skills: [],
    target: null,
    force: false,
    dryRun: false,
  };

  if (command === "-h" || command === "--help") return { command: "help", options };

  for (let index = 0; index < args.length; index += 1) {
    const arg = args[index];
    if (arg === "-h" || arg === "--help") return { command: "help", options };
    if (arg === "--force") {
      options.force = true;
      continue;
    }
    if (arg === "--dry-run") {
      options.dryRun = true;
      continue;
    }

    const [flag, inlineValue] = arg.split("=", 2);
    if (["--agent", "--scope", "--skill", "--target"].includes(flag)) {
      const value = inlineValue || consumeValue(args, index, flag);
      if (!inlineValue) index += 1;
      if (flag === "--agent") options.agent = canonicalAgent(value);
      if (flag === "--scope") options.scope = value;
      if (flag === "--target") options.target = path.resolve(value);
      if (flag === "--skill") options.skills.push(...value.split(",").filter(Boolean));
      continue;
    }
    fail(`Unknown option "${arg}". Use --help for usage.`);
  }

  if (command !== "install" && command !== "targets" && command !== "help") {
    fail(`Unknown command "${command}". Use --help for usage.`);
  }
  if (!["user", "project"].includes(options.scope)) {
    fail(`Unknown scope "${options.scope}". Choose user or project.`);
  }
  if (options.target && options.agent === "all") {
    fail("--target can only be used with one agent, not --agent all.");
  }

  const requestedSkills = options.skills.length ? options.skills : SKILLS;
  if (requestedSkills.includes("all")) {
    options.skills = SKILLS;
  } else {
    const invalid = requestedSkills.filter((skill) => !SKILLS.includes(skill));
    if (invalid.length) fail(`Unknown skill "${invalid[0]}". Choose: ${SKILLS.join(", ")}.`);
    options.skills = [...new Set(requestedSkills)];
  }
  return { command, options };
}

function targetFor(agent, scope, cwd) {
  return AGENTS[agent][scope](cwd);
}

function resolveTargets(options, cwd) {
  if (options.target) return [{ agent: options.agent, directory: options.target }];
  const agents = options.agent === "all" ? Object.keys(AGENTS).filter((name) => name !== "generic") : [options.agent];
  return agents.map((agent) => ({ agent, directory: targetFor(agent, options.scope, cwd) }));
}

function skillSourceRoot() {
  return path.resolve(__dirname, "..", "skills");
}

function assertSources(skills) {
  const root = skillSourceRoot();
  for (const skill of skills) {
    const source = path.join(root, skill);
    if (!fs.existsSync(path.join(source, "SKILL.md"))) {
      fail(`Package is missing ${path.relative(process.cwd(), path.join(source, "SKILL.md"))}.`);
    }
  }
}

function installTarget(target, skills, options) {
  const sourceRoot = skillSourceRoot();
  for (const skill of skills) {
    const source = path.join(sourceRoot, skill);
    const destination = path.join(target.directory, skill);
    const exists = fs.existsSync(destination);
    const action = exists ? (options.force ? "replace" : "blocked") : "install";

    if (options.dryRun) {
      console.log(`${action}: ${destination}`);
      continue;
    }
    if (exists && !options.force) {
      fail(`${destination} already exists. Use --force to replace it.`);
    }

    fs.mkdirSync(target.directory, { recursive: true });
    if (exists) fs.rmSync(destination, { recursive: true, force: true });
    fs.cpSync(source, destination, { recursive: true, errorOnExist: true });
    console.log(`${options.force && exists ? "replaced" : "installed"} ${skill} -> ${destination}`);
  }
}

function assertNoConflicts(targets, skills, options) {
  if (options.force || options.dryRun) return;
  const conflicts = [];
  for (const target of targets) {
    for (const skill of skills) {
      const destination = path.join(target.directory, skill);
      if (fs.existsSync(destination)) conflicts.push(destination);
    }
  }
  if (conflicts.length) {
    fail(`${conflicts[0]} already exists. Use --force to replace existing skill directories.`);
  }
}

function printTargets(scope, cwd) {
  for (const [agent, config] of Object.entries(AGENTS)) {
    console.log(`${agent}: ${targetFor(agent, scope, cwd)}`);
  }
}

function main(argv = process.argv.slice(2)) {
  const { command, options } = parseArgs(argv);
  if (command === "help") {
    process.stdout.write(usage());
    return 0;
  }

  const cwd = process.cwd();
  if (command === "targets") {
    if (options.target) fail("--target is not valid for targets.");
    printTargets(options.scope, cwd);
    return 0;
  }

  assertSources(options.skills);
  const targets = resolveTargets(options, cwd);
  assertNoConflicts(targets, options.skills, options);
  for (const target of targets) {
    console.log(`${options.dryRun ? "would install" : "installing"} for ${target.agent}: ${target.directory}`);
    installTarget(target, options.skills, options);
  }
  return 0;
}

try {
  process.exitCode = main();
} catch (error) {
  console.error(`Error: ${error.message}`);
  process.exitCode = 1;
}
