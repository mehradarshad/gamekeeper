const fs = require("node:fs");
const vm = require("node:vm");
const path = require("node:path");

const files = [
  "tests/web_check.js", "web/catalog.js", "web/app.js",
  "web/room.js", "tests/web_assert.js"
];
const context = vm.createContext({
  print: console.log,
  quit: code => { process.exitCode = code; }
});
for (const filename of files) {
  const source = fs.readFileSync(path.join(__dirname, "..", filename), "utf8");
  vm.runInContext(source, context, {filename});
}
