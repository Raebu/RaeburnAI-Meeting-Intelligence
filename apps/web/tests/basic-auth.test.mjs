import assert from "node:assert/strict";
import { test } from "node:test";
import { authorise } from "../lib/basic-auth.mjs";

const basic = (value) => "Basic " + Buffer.from(value).toString("base64");

test("only the right password is accepted", () => {
  assert.equal(authorise(basic("martin:correct-horse"), "correct-horse", true), 200);
  for (const header of [null, "", "Bearer x", "Basic", "Basic %%%", basic("m:wrong"), basic("m:correct-hors"), basic("m:correct-horse2")])
    assert.equal(authorise(header, "correct-horse", true), 401);
});

test("production refuses to run open", () => {
  assert.equal(authorise(null, "", true), 503);
  assert.equal(authorise(null, undefined, false), 200);
});
