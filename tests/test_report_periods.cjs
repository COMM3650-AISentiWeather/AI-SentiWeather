const assert = require("node:assert/strict");
const fs = require("node:fs");
const vm = require("node:vm");

// Exercise the same grouping helpers used by the report, without a browser.
const source = fs.readFileSync("site/app.js", "utf8");
const start = source.indexOf("function bucket(d,");
const end = source.indexOf("function makeChart(", start);
assert.ok(start >= 0 && end > start, "report helpers must be present");
const sandbox = {};
vm.runInNewContext(`
  const isoDate = t => new Date(t).toISOString().slice(0, 10);
  const shift = (d, n) => isoDate(Date.parse(d + "T00:00:00Z") + n * 86400000);
  ${source.slice(start, end)}
  this.helpers = { reportPeriods, bucketAxis, timelineUsesBars };
`, sandbox);
const { reportPeriods, bucketAxis, timelineUsesBars } = sandbox.helpers;

let periods = reportPeriods(["2026-11-22", "2026-11-28"], "Week");
assert.deepEqual(JSON.parse(JSON.stringify(periods.map(p => [p.from, p.to, p.partial]))), [
  ["2026-11-22", "2026-11-22", true],
  ["2026-11-23", "2026-11-28", true]
]);
assert.match(periods[0].label, /22 Nov 2026 \*$/);
assert.equal(bucketAxis(periods, "Week").type, "category");

periods = reportPeriods(["2026-11-22", "2026-11-28"], "Month");
assert.equal(periods.length, 1);
assert.equal(periods[0].from, "2026-11-22");
assert.equal(periods[0].to, "2026-11-28");
assert.equal(periods[0].partial, true);
assert.equal(timelineUsesBars("count", "Month", 1), true);
assert.equal(timelineUsesBars("score", "Month", 1), true);

periods = reportPeriods(["2028-02-01", "2028-03-02"], "Month");
assert.equal(periods[0].to, "2028-02-29");
assert.equal(periods[0].partial, false);
assert.equal(periods[1].to, "2028-03-02");
assert.equal(periods[1].partial, true);
periods = reportPeriods(["2026-12-28", "2027-01-03"], "Week");
assert.equal(periods.length, 1);
assert.equal(periods[0].partial, false);
assert.match(periods[0].label, /2026.*2027/);
assert.equal(timelineUsesBars("count", "Day", 7), false);
assert.equal(timelineUsesBars("score", "Week", 2), false);
assert.equal(timelineUsesBars("count", "Week", 2), true);
assert.equal(timelineUsesBars("score", "Day", 1), true);
assert.equal(bucketAxis(reportPeriods(["2026-11-22", "2026-11-28"], "Day"), "Day").type, "date");
console.log("Report period grouping checks passed.");
