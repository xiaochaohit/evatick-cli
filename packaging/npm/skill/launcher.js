#!/usr/bin/env node

"use strict";

const fs = require("node:fs");
const os = require("node:os");
const path = require("node:path");

const packageRoot = path.resolve(__dirname, "..");
const source = path.join(packageRoot, "skill", "eva");
const codexRoot = path.resolve(
  process.env.CODEX_HOME || path.join(os.homedir(), ".codex"),
);
const skillsRoot = path.join(codexRoot, "skills");
const target = path.join(skillsRoot, "eva");

function fail(message) {
  console.error(message);
  process.exit(1);
}

function stageSkill() {
  fs.mkdirSync(skillsRoot, { recursive: true });
  const temporary = path.join(
    skillsRoot,
    `.eva.install-${process.pid}-${Date.now()}`,
  );
  fs.cpSync(source, temporary, { recursive: true, errorOnExist: true });
  return temporary;
}

function install() {
  if (fs.existsSync(target)) {
    fail(
      `EVA Skill already exists at ${target}. Run "eva-skill update" to replace it safely.`,
    );
  }
  const temporary = stageSkill();
  fs.renameSync(temporary, target);
  console.log(JSON.stringify({ installed: true, path: target }));
}

function update() {
  if (!fs.existsSync(target)) {
    fail(
      `EVA Skill is not installed at ${target}. Run "eva-skill install" first.`,
    );
  }
  const temporary = stageSkill();
  const backup = path.join(
    skillsRoot,
    `eva.backup-${Date.now()}-${process.pid}`,
  );
  fs.renameSync(target, backup);
  try {
    fs.renameSync(temporary, target);
  } catch (error) {
    fs.renameSync(backup, target);
    throw error;
  }
  console.log(JSON.stringify({ updated: true, path: target, backup }));
}

function status() {
  console.log(
    JSON.stringify({
      installed: fs.existsSync(path.join(target, "SKILL.md")),
      path: target,
    }),
  );
}

const command = process.argv[2];
if (command === "install") install();
else if (command === "update") update();
else if (command === "status") status();
else {
  fail("Usage: eva-skill install|update|status");
}
