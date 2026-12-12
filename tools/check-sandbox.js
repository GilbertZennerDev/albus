const fs = require("fs"), path = require("path");
const html = fs.readFileSync(path.join(__dirname, "..", "sandbox.html"), "utf8");
const lessons = JSON.parse(html.match(/<script id="lessons" type="application\/json">([\s\S]*?)<\/script>/)[1]);
const js = html.split("<script>")[1].split("/* ============ Oberfläche")[0];
const {run} = new Function(js + "; return {run};")();
let bad = 0;
for (const l of lessons) {
  const r = run(l.solution, l.stdin || ""), got = (r.error || r.out).trim();
  if (r.error || got !== l.expected.trim()) { bad++; console.log("FEHLER", l.id, JSON.stringify(got), "erwartet", JSON.stringify(l.expected)); }
}
const cp = require("child_process"), os = require("os");
const extra = [
  'save "say \\"hi\\" \\\\ a\\nb" as q\nwrite q to console\nwrite "x" and "//no" # c',
  'save """\n    <p class="a">one</p>\n      two # t\n    """ as t\nwrite t to console\nwrite size of t to console',
  'save "a <b> & c" as title\nsave "<i>ok</i>" as body\nwrite fill "<h1>{title}</h1>{!body} p{color:red}" to console',
  'init bigdata d\nadd 4 to d\nadd 5 to d\nadd 6 to d\nfor each n in d:\n    if n equal 6 do break\n    write n to console\nwrite "after" to console',
  'fn find with items:\n    for each n in items:\n        if n equal 5 do return n\n    return 0\ninit bigdata d\nadd 4 to d\nadd 5 to d\nwrite find d to console',
  'fn run:\n    init counter n\n    loop until n equals 100:\n        up n\n        if n equal 3 do break\n    write n to console\nexec run',
  'init text t\nadd "a" to t\nadd "b" to t\nadd "c" to t\nsave "B" to line 2 of t\nwrite bigtext t to console\nwrite line 2 of t and size of t to console',
  'write 2 plus 3 times 4 to console\nwrite plus 2 and times 3 and 4 to console\nsave 10 minus 4 minus 3 as n\nwrite n and 8 over 2 times 3 to console\nsave 5 as a\nwrite a plus 1 times a to console',
  'write 1 to console\nbreak',
  'save 5 as n\nfor each x in n:\n    write x to console',
  'write 1 to console\nsave """ as t\nabc',
];
const tmp = path.join(os.tmpdir(), "albus-sandbox-cmp.alb");
for (const src of extra) {
  fs.writeFileSync(tmp, src);
  const py = cp.spawnSync("python", [path.join(__dirname, "..", "albus.py"), tmp], {encoding: "utf8"});
  const r = run(src, ""), got = (r.error || r.out).trim();
  const want = ((py.stdout || "") + (py.stderr || "")).replace(/\r\n/g, "\n").trim();
  const ok = r.error ? /Zeile \d+/.test(got) && /Zeile \d+/.test(want) : got === want;
  if (!ok) { bad++; console.log("ABWEICHUNG", JSON.stringify(src), "\n  js:", JSON.stringify(got), "\n  py:", JSON.stringify(want)); }
}
console.log(bad ? bad + " Lektionen falsch" : "ok " + lessons.length + " Lektionen stimmen mit albus.py überein");
process.exit(bad ? 1 : 0);
