#!/usr/bin/env node

const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const SKILLS = ["sr-create", "sr-research", "sr-experiment", "sr-freeze"];

function printHelp() {
  process.stdout.write(`Install the SR strategy research skills for Codex.

Usage:
  strategy-research-skills [options]

Options:
  --force          Replace existing skill directories
  --skill <name>   Install one skill (may be repeated)
  --target <path>  Install into a custom skills directory
  -h, --help       Show this help

By default, skills are copied to $CODEX_HOME/skills or ~/.codex/skills.
`);
}

function parseArgs(argv) {
  const options = { force: false, selected: [], target: null };

  for (let index = 0; index < argv.length; index += 1) {
    const argument = argv[index];
    if (argument === "--force") {
      options.force = true;
    } else if (argument === "--skill" || argument === "--target") {
      const value = argv[index + 1];
      if (!value || value.startsWith("--")) {
        throw new Error(`${argument} requires a value`);
      }
      index += 1;
      if (argument === "--skill") {
        options.selected.push(value);
      } else {
        options.target = value;
      }
    } else if (argument === "--help" || argument === "-h") {
      printHelp();
      process.exit(0);
    } else {
      throw new Error(`unknown option: ${argument}`);
    }
  }

  const unknown = options.selected.filter((name) => !SKILLS.includes(name));
  if (unknown.length > 0) {
    throw new Error(
      `unknown skill: ${unknown.join(", ")} (expected one of: ${SKILLS.join(", ")})`,
    );
  }

  options.selected = options.selected.length > 0
    ? [...new Set(options.selected)]
    : SKILLS;
  return options;
}

function defaultTarget() {
  const codexHome = process.env.CODEX_HOME || path.join(os.homedir(), ".codex");
  return path.join(codexHome, "skills");
}

function replaceAtomically(source, destination) {
  const parent = path.dirname(destination);
  const token = `${process.pid}-${Date.now()}-${Math.random().toString(16).slice(2)}`;
  const staging = path.join(parent, `.${path.basename(destination)}.staging-${token}`);
  const backup = path.join(parent, `.${path.basename(destination)}.backup-${token}`);

  fs.cpSync(source, staging, { recursive: true });
  let movedExisting = false;
  try {
    if (fs.existsSync(destination)) {
      fs.renameSync(destination, backup);
      movedExisting = true;
    }
    fs.renameSync(staging, destination);
    if (movedExisting) {
      fs.rmSync(backup, { recursive: true, force: true });
    }
  } catch (error) {
    fs.rmSync(staging, { recursive: true, force: true });
    if (movedExisting && !fs.existsSync(destination) && fs.existsSync(backup)) {
      fs.renameSync(backup, destination);
    }
    throw error;
  }
}

function install(options) {
  const sourceRoot = path.resolve(__dirname, "..", "skills");
  const targetRoot = path.resolve(options.target || defaultTarget());
  const missing = options.selected
    .map((name) => path.join(sourceRoot, name))
    .filter((source) => !fs.existsSync(source) || !fs.statSync(source).isDirectory());
  const conflicts = options.selected.filter((name) =>
    fs.existsSync(path.join(targetRoot, name)),
  );

  if (missing.length > 0) {
    throw new Error(`package is missing skill directories: ${missing.join(", ")}`);
  }
  if (conflicts.length > 0 && !options.force) {
    throw new Error(
      `refusing to replace existing skills: ${conflicts.join(", ")}. `
      + "Re-run with --force to update them.",
    );
  }

  fs.mkdirSync(targetRoot, { recursive: true });
  for (const name of options.selected) {
    const source = path.join(sourceRoot, name);
    replaceAtomically(source, path.join(targetRoot, name));
    process.stdout.write(`Installed ${name}\n`);
  }
  process.stdout.write(`Installed ${options.selected.length} skill(s) into ${targetRoot}\n`);
}

function main() {
  try {
    install(parseArgs(process.argv.slice(2)));
  } catch (error) {
    process.stderr.write(`ERROR: ${error.message}\n`);
    process.exitCode = 1;
  }
}

main();
