// Pure calculator regressions: no browser, network, database or npm dependencies.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const page = fs.readFileSync(path.join(__dirname, '../src/carbonx/api/static/calculator.html'), 'utf8');
const data = JSON.parse(page.match(/<script id="data" type="application\/json">([\s\S]*?)<\/script>/)[1]);
const block = page.split('/* ==== PURE LOGIC START ====')[1].split('/* ==== PURE LOGIC END ====')[0].replace(/^[^\n]*\n/, '');
const api = new Function('DATA', block + '; return {validate, billCoverage, comparisonWarnings, parseTable, allocate, perFy, compare, buildSheet};')(data);
const row = (extra = {}) => ({start:'2022-10-04', end:'2022-11-01', kwh:1215, meter:'main', unit:'kWh', electricity:'grid', treatment:'include', confirmed:true, ...extra});
const check = rows => api.validate(rows, data.table);

test('unreviewed rows block the entire calculation', () => {
  const r = check([row(), row({meter:'second', confirmed:false})]);
  assert.equal(r.good.length, 0); assert.match(r.msgs.join(' '), /confirm/);
});
test('wrong units, solar and net-billed quantities cannot masquerade as grid imports', () => {
  for (const unit of ['kVAh','INR','unknown']) assert.equal(check([row({unit})]).good.length, 0);
  for (const electricity of ['solar','net','unknown']) assert.equal(check([row({electricity})]).good.length, 0);
  assert.equal(check([row({kwh:1.215,unit:'MWh'})]).good[0].kwh,1215);
});
test('same-meter duplicates, nested overlaps and revised references block totals', () => {
  for (const rows of [[row(),row()], [row(), row({start:'2022-10-05',end:'2022-10-10'})],
    [row({billref:'B1'}),row({start:'2022-11-01',end:'2022-12-01',billref:'b1'})],
    [row(),row({meter:' MAIN '})]]) assert.match(check(rows).msgs.join(' '),/overlap|duplicate/);
  assert.equal(check([row(),row({meter:'second'})]).good.length,2);
  assert.equal(check([row(),row({start:'2022-11-01',end:'2022-12-01'})]).good.length,2);
});
test('exclusions require a reason and do not count consumption', () => {
  assert.equal(check([row(),row({treatment:'exclude'})]).good.length,0);
  const result = check([row(),row({treatment:'exclude',reviewnote:'Superseded by corrected invoice'})]);
  assert.equal(result.good.length,1); assert.equal(result.good[0].kwh,1215);
});
test('coverage distinguishes gaps, partial months, meters and leap years', () => {
  const result = check([row(),row({start:'2022-11-04',end:'2022-12-01'})]);
  assert.equal(result.coverage[0].gapDays,3); assert.equal(result.coverage[0].days,55);
  assert.match(result.warnings.join(' '),/partial-year/);
  const leap = check([row({start:'2023-04-01',end:'2024-04-01'})]);
  assert.equal(leap.coverage[0].days,366); assert.equal(leap.warnings.length,0);
  const coverage = check([row({start:'2023-04-01',end:'2023-04-06'}),row({start:'2024-04-01',end:'2024-05-01'})]).coverage;
  assert.match(api.comparisonWarnings(coverage,{base:'FY2023-24',cur:'FY2024-25',months:[0]}).join(' '),/Incomplete/);
  assert.match(api.comparisonWarnings(check([row(),row({meter:'other',start:'2023-10-01',end:'2023-11-01'})]).coverage,{base:'FY2022-23',cur:'FY2023-24',months:[6]}).join(' '),/Different meters/);
});
test('invalid dates, enormous ranges and non-finite values are rejected', () => {
  for (const extra of [{start:'2022-10-00'},{start:'2023-02-29'},{start:'0001-01-01'}, {end:'9999-01-01'}, {kwh:Infinity},{kwh:NaN},{kwh:-1}]) assert.equal(check([row(extra)]).good.length,0);
  assert.equal(check([row({kwh:0})]).good.length,1);
});
test('imports reject malformed comma counts and invalid months without crashing', () => {
  for (const input of ['2025-05-01,2025-06-01,110,000','start,end,kwh\n2025-05-01,2025-06-01,110,000','2025-13,100','2025-00,100']) {
    const parsed = api.parseTable(input); assert.equal(parsed.rows.length,0); assert.ok(parsed.problems.length);
  }
  const parsed = api.parseTable('start,end,kwh,meter_id,bill_reference\n2022-10-04,2022-11-01,1215,A,b1');
  assert.equal(parsed.rows[0].meter,'A'); assert.equal(parsed.rows[0].billref,'b1');
});
test('real bill case uses metered kWh, not tariff kVAh; preserves its review evidence', async () => {
  const c = data.case_study;
  assert.equal((c.new_kwh-c.old_kwh)*c.multiplier,c.kwh);
  assert.equal(c.kwh,1215); assert.equal(c.kvah,1238);
  assert.equal((new Date(c.end)-new Date(c.start))/86400000,c.days);
  const valid = check([row({start:c.start,end:c.end,kwh:c.kwh,source:{url:c.source_url,sha256:c.source_pdf_sha256}})]);
  const sheet = await api.buildSheet(valid.good,data.table,'latest',[],null,false,[],{});
  assert.ok(Math.abs(Number(sheet.per_fy['FY2022-23'].tco2)-0.8699438386648975)<1e-9);
  assert.equal(sheet.rows[0].review.source.sha256,c.source_pdf_sha256);
  assert.equal(valid.coverage[0].days,28);
});
