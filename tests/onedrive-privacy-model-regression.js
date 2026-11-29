#!/usr/bin/env node
"use strict"

const assert = require("node:assert/strict")
const Model = require("../shinigami.onedrive/integration/Model.js")

const privateFixture = "FIXTURE_PRIVATE_PATH_DO_NOT_RENDER"
const parsed = Model.parseStatus(JSON.stringify({
  ok: true,
  statusText: "Attention needed",
  lastError: `ERROR: sync failed at ${privateFixture}`,
  quotaError: `quota response included ${privateFixture}`,
  syncStatusError: `Graph response included ${privateFixture}`,
  remoteError: `quota failure at ${privateFixture}; sync failure at ${privateFixture}`,
  remoteStatus: `ERROR: remote status included ${privateFixture}`,
  files: [{
    name: "fixture-file.txt",
    path: "/fixture/fixture-file.txt",
    folder: "/fixture",
    modifiedTs: 89,
  }],
  activity: [
    {
      kind: "error",
      category: "untrusted-category",
      severity: "error",
      ts: 123,
      recovered: false,
      title: `ERROR: private diagnostic ${privateFixture}`,
      detail: `private stack ${privateFixture}`,
      path: `/private/${privateFixture}`,
    },
    {
      kind: "error",
      category: "integrity",
      severity: "fatal",
      ts: 124,
      recovered: true,
      title: `raw journal text ${privateFixture}`,
      detail: `private diagnostic ${privateFixture}`,
      path: `/private/${privateFixture}`,
    },
    {
      kind: "file",
      ts: 125,
      title: "fixture-file.txt",
      detail: "changed in /fixture",
      path: "/fixture/fixture-file.txt",
    },
    {
      kind: "unknown",
      ts: 126,
      title: `unknown activity ${privateFixture}`,
      detail: `unknown activity ${privateFixture}`,
    },
  ],
}))

assert.equal(parsed.lastError, "OneDrive reported a sync error")
assert.equal(parsed.quotaError, "Cloud quota check failed")
assert.equal(parsed.syncStatusError, "Cloud sync check failed")
assert.equal(parsed.remoteError, "Cloud quota check failed; Cloud sync check failed")
assert.equal(parsed.remoteStatus, "Could not determine")
assert.equal(Model.parseStatus(JSON.stringify({ ok: true })).remoteStatus, "Not checked")
assert.deepEqual(parsed.files, [{
  name: "fixture-file.txt",
  path: "/fixture/fixture-file.txt",
  folder: "/fixture",
  modifiedTs: 89,
}])

const rows = Model.activityRows(parsed)
assert.equal(rows.length, 3)
assert.deepEqual(rows[0], {
  kind: "error",
  category: "generic",
  severity: "error",
  ts: 123,
  recovered: false,
  title: "Sync error",
  detail: "",
  path: "",
})
assert.deepEqual(rows[1], {
  kind: "error",
  category: "integrity",
  severity: "fatal",
  ts: 124,
  recovered: true,
  title: "Upload integrity failure — recovered",
  detail: "The issue has cleared.",
  path: "",
})
assert.equal(rows[2].kind, "file")
assert.equal(rows[2].title, "fixture-file.txt")
assert.equal(rows[2].path, "/fixture/fixture-file.txt")
assert.equal(JSON.stringify(parsed).includes(privateFixture), false)
assert.equal(JSON.stringify(rows).includes(privateFixture), false)
assert.equal(
  Model.elideStatus(`fatal: sync failed at ${privateFixture}`),
  "OneDrive reported a fatal sync error",
)
assert.equal(
  Model.elideStatus(`request timed out at ${privateFixture}`),
  "OneDrive operation timed out",
)
assert.equal(
  Model.elideStatus(`arbitrary helper output ${privateFixture}`),
  "OneDrive operation failed",
)

process.stdout.write("OneDrive privacy model regression passed\n")
