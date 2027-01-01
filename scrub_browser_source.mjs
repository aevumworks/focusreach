// Convert only the three exact, pinned source helpers into a browser script.
import {readFileSync} from "node:fs";
import {createHash} from "node:crypto";
import {stripTypeScriptTypes} from "node:module";
import assert from "node:assert/strict";
const raw=readFileSync(process.argv[2]);
assert.equal(createHash("sha1").update(`blob ${raw.length}\0`).update(raw).digest("hex"),"932b01a4a612de142fbba9ea8e72d466d36a6956");
const source=raw.toString();
const start=source.indexOf("  const findElementBestY ="),end=source.indexOf("  const getTouch =",start);
assert(start>=0&&end>start);
console.log(stripTypeScriptTypes(source.slice(start,end),{mode:"strip"}));
