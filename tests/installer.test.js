const assert = require("node:assert/strict");
const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");
const { execFileSync } = require("node:child_process");
const test = require("node:test");

const ROOT = path.resolve(__dirname, "..");
const INSTALLER = path.join(ROOT, "bin", "install.js");

function run(args, cwd) {
  return execFileSync(process.execPath, [INSTALLER, ...args], {
    cwd,
    encoding: "utf8",
    stdio: ["ignore", "pipe", "pipe"],
  });
}

test("installs a selected skill into an explicit target", () => {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "sr-skills-"));
  const target = path.join(directory, "skills");
  run(["install", "--target", target, "--skill", "sr-create"], directory);
  assert.ok(fs.existsSync(path.join(target, "sr-create", "SKILL.md")));
  assert.ok(fs.existsSync(path.join(target, "sr-create", "references", "create-workflow.md")));
  assert.equal(fs.existsSync(path.join(target, "sr-research")), false);
});

test("refuses to overwrite without --force and replaces with --force", () => {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "sr-skills-"));
  const target = path.join(directory, "skills");
  run(["install", "--target", target, "--skill", "sr-create"], directory);
  fs.writeFileSync(path.join(target, "sr-create", "local-note.txt"), "keep me?\n");
  assert.throws(
    () => run(["install", "--target", target, "--skill", "sr-create"], directory),
    /already exists/,
  );
  run(["install", "--target", target, "--skill", "sr-create", "--force"], directory);
  assert.equal(fs.existsSync(path.join(target, "sr-create", "local-note.txt")), false);
});

test("supports project-scoped generic installation and dry-run", () => {
  const directory = fs.mkdtempSync(path.join(os.tmpdir(), "sr-skills-"));
  const output = run(
    ["install", "--agent", "generic", "--scope", "project", "--skill", "sr-freeze", "--dry-run"],
    directory,
  );
  assert.match(output, /\.agents[\\/]skills/);
  assert.equal(fs.existsSync(path.join(directory, ".agents")), false);
});
