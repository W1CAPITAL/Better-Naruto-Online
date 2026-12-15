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
