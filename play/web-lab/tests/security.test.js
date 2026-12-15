import test from "node:test";
import assert from "node:assert/strict";
import { classifyArchiveEntry } from "../security.js";

test("accepts SWFs under a build directory", () => {
  assert.deepEqual(classifyArchiveEntry("PT_NarutoAlpha6.00Build300/assets/battle/role/left/10001.swf"), {safe:true,kind:"swf",reason:""});
});
test("rejects parent traversal and absolute paths", () => {
  for (const path of ["../Cookies", "assets/../../Cookies", "/root/entry.swf", "C:/Users/test/entry.swf"]) {
    assert.equal(classifyArchiveEntry(path).safe, false, path);
  }
});
test("rejects browser profile and authentication data", () => {
  for (const path of ["Default/Cookies", "Default/Local Storage/leveldb/0001.ldb", "Default/IndexedDB/example", "Default/Login Data", "Default/History", "Default/Cache/f_000001"]) {
    assert.equal(classifyArchiveEntry(path).safe, false, path);
  }
});
test("allows ordinary images and XML as resources", () => {
  assert.equal(classifyArchiveEntry("assets/scene/map/30001/tile.jpg").kind, "resource");
  assert.equal(classifyArchiveEntry("config/SkillCFG.xml").safe, true);
});
test("rejects local databases and journals", () => {
  for (const path of ["cache.sqlite", "account.db", "profile.sqlite3", "index.journal"]) {
    assert.equal(classifyArchiveEntry(path).safe, false, path);
  }
});

import { isArchiveContainer, isAirBootstrapSwf, parseAirApplicationDescriptor } from "../security.js";

test("treats Android APKs as local ZIP containers", () => {
  assert.equal(isArchiveContainer("BNO-Android-1.3.23.apk"), true);
  assert.equal(isArchiveContainer("resources.ZIP"), true);
  assert.equal(isArchiveContainer("entry.swf"), false);
});

test("identifies the AIR bootstrap separately from game SWFs", () => {
  assert.equal(isAirBootstrapSwf("assets/NarutoAir.swf"), true);
  assert.equal(isAirBootstrapSwf("PT_NarutoAlpha9.44Build300/entry.swf"), false);
});

test("reads only app identity metadata from an AIR descriptor", () => {
  const xml = '<application><id>br.davi.narutoair.c71r2</id><versionNumber>1.3.18</versionNumber><name>Naruto Online Mobile</name></application>';
  assert.deepEqual(parseAirApplicationDescriptor(xml), {
    id: "br.davi.narutoair.c71r2",
    version: "1.3.18",
    name: "Naruto Online Mobile"
  });
});

test("returns empty metadata for an APK without an AIR descriptor", () => {
  assert.deepEqual(parseAirApplicationDescriptor(""), { id: "", version: "", name: "" });
});

import worker from "../worker.js";

test("serves the public lab shell with local APK support", async () => {
  const response = await worker.fetch(new Request("https://bno-web-lab.example.workers.dev/"));
  const html = await response.text();
  assert.equal(response.status, 200);
  assert.match(response.headers.get("content-type"), /text\/html/);
  assert.match(html, /PUBLIC LAB/);
  assert.match(html, /\.apk/);
  assert.match(html, /não são enviados/);
});

test("serves the APK parser as a JavaScript module", async () => {
  const response = await worker.fetch(new Request("https://bno-web-lab.example.workers.dev/security.js"));
  const body = await response.text();
  assert.equal(response.status, 200);
  assert.match(response.headers.get("content-type"), /javascript/);
  assert.match(body, /isArchiveContainer/);
  assert.match(body, /parseAirApplicationDescriptor/);
});

test("does not expose an upload endpoint or accept POST", async () => {
  const response = await worker.fetch(new Request("https://bno-web-lab.example.workers.dev/upload", { method: "POST" }));
  assert.equal(response.status, 405);
  assert.equal(response.headers.get("allow"), "GET, HEAD");
});

test("returns 404 for unlisted paths", async () => {
  const response = await worker.fetch(new Request("https://bno-web-lab.example.workers.dev/private.zip"));
  assert.equal(response.status, 404);
});
