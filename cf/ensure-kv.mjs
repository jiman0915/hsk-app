// KV 네임스페이스 hsk4-sync 를 찾거나 만들어서 wrangler.jsonc 에 id 를 넣음
import { execSync } from "node:child_process";
import fs from "node:fs";
const run = (c) => execSync(c, { encoding: "utf8", stdio: ["ignore", "pipe", "inherit"] });
let list = [];
try { list = JSON.parse(run("wrangler kv namespace list")); } catch (e) { console.error("list 실패", e.message); }
let ns = list.find((n) => n.title === "hsk4-sync" || n.title.endsWith("hsk4-sync"));
if (!ns) {
  const out = run("wrangler kv namespace create hsk4-sync");
  const m = out.match(/"?id"?\s*[:=]\s*"([0-9a-f]{32})"/);
  if (!m) { console.error(out); process.exit(1); }
  ns = { id: m[1] };
}
const p = "wrangler.jsonc";
fs.writeFileSync(p, fs.readFileSync(p, "utf8").replace("__KV_ID__", ns.id));
console.log("KV id:", ns.id);
