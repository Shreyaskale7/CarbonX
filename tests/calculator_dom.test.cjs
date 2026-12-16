// Run with jsdom available via NODE_PATH; see docs/CALCULATOR.md.
// Executes the entire shipped HTML and exercises its actual DOM event handlers.
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const {JSDOM, VirtualConsole} = require('jsdom');
const root = path.join(__dirname,'..');
const html = fs.readFileSync(path.join(root,'src/carbonx/api/static/calculator.html'),'utf8');
const settle = async () => { for(let i=0;i<5;i++) await new Promise(r=>setImmediate(r)); };
async function open() {
  const errors=[], blobs=new Map(), downloads=[];
  const console = new VirtualConsole(); console.on('jsdomError',e=>errors.push(e.message));
  const dom = new JSDOM(html,{url:'https://calculator.test/',runScripts:'dangerously',virtualConsole:console,beforeParse(w){
    w.TextEncoder=TextEncoder; w.Blob=Blob;
    w.URL.createObjectURL=b=>{const u='blob:test-'+blobs.size;blobs.set(u,b);return u;};
    w.URL.revokeObjectURL=()=>{}; w.print=()=>{};
    w.HTMLAnchorElement.prototype.click=function(){downloads.push({name:this.download,blob:blobs.get(this.href)});};
  }});
  const w=dom.window, $=id=>w.document.getElementById(id);
  const change=(id,value)=>{const e=$(id);e.value=value;e.dispatchEvent(new w.Event('change',{bubbles:true}));};
  const confirm=()=>{ $('confirmed').checked=true;$('confirmed').dispatchEvent(new w.Event('change',{bubbles:true}));};
  await settle(); assert.deepEqual(errors,[]);
  return {dom,w,$,change,confirm,errors,downloads};
}
test('real case pauses until confirmation; sheet, CSV, save/restore and editing work',async()=>{
  const {dom,w,$,change,confirm,errors,downloads}=await open();
  try {
    assert.equal($('dl').disabled,false); assert.match($('resultstatus').textContent,/synthetic/i);
    $('case').click(); await settle();
    assert.equal($('dl').disabled,true);assert.match($('fytable').textContent,/paused/);
    assert.equal($('review').classList.contains('hidden'),false);
    assert.match($('sourceinfo').textContent,/page 18/);
    confirm(); await settle();
    assert.equal($('dl').disabled,false);assert.match($('fytable').textContent,/28\/365 days/);
    $('dl').click(); const sheet=JSON.parse(await downloads.at(-1).blob.text());
    assert.equal(sheet.rows[0].kwh,'1215');assert.equal(sheet.input_review[0].confirmed,true);
    assert.equal(sheet.coverage[0].days,28);assert.match(sheet.warnings.join(' '),/partial-year/);
    fs.mkdirSync(path.join(root,'tmp/calculator-check'),{recursive:true});
    fs.writeFileSync(path.join(root,'tmp/calculator-check/real-case-sheet.json'),JSON.stringify(sheet,null,2));
    $('csvdl').click();assert.match(await downloads.at(-1).blob.text(),/user_confirmed_not_verified,partial_year,newest_in_registry/);
    change('policy','first');await settle();$('save').click();$('clear').click();await settle();
    assert.equal($('dl').disabled,true);assert.equal($('market').textContent,'');
    $('restore').click();await settle();assert.equal($('policy').value,'first');assert.equal($('dl').disabled,false);
    const reading=w.document.querySelector('[aria-label="kwh row 1"]');reading.value='1300';reading.dispatchEvent(new w.Event('input',{bubbles:true}));
    assert.equal($('confirmed').checked,false);assert.equal($('dl').disabled,true);assert.equal($('sheetinfo').textContent,'');
    assert.deepEqual(errors,[]);
  } finally {dom.window.close();}
});
test('duplicate correction, unit review, missing days and imports fail safely',async()=>{
  const {dom,w,$,change,confirm,errors}=await open();
  try {
    $('paste').value='start,end,kwh,meter,billref\n2022-10-04,2022-11-01,1215,A,original\n2022-10-04,2022-11-01,1238,A,correction';$('pastego').click();
    confirm();w.document.querySelector('[data-review-row="1"]').click();confirm();await settle();
    assert.equal($('dl').disabled,true);assert.match($('issues').textContent,/same-meter overlap/);
    change('treatment','exclude');assert.equal($('dl').disabled,true);
    change('reviewnote','Duplicate rejected after checking meter readings');await settle();assert.equal($('dl').disabled,false);
    w.document.querySelector('[data-review-row="0"]').click();
    const unit=w.document.querySelector('[aria-label="unit row 1"]');unit.value='kVAh';unit.dispatchEvent(new w.Event('change',{bubbles:true}));confirm();await settle();
    assert.equal($('dl').disabled,true);assert.match($('issues').textContent,/kVAh/);
    unit.value='kWh';unit.dispatchEvent(new w.Event('change',{bubbles:true}));confirm();await settle();assert.equal($('dl').disabled,false);
    change('meter','<img src=x onerror=alert(1)>');confirm();await settle();
    assert.equal($('issues').querySelector('img'),null);assert.match($('issues').textContent,/<img/);
    $('paste').value='2025-05-01,2025-06-01,110,000';$('pastego').click();await settle();
    assert.equal($('dl').disabled,true);assert.match($('issues').textContent,/import it again/);
    assert.deepEqual(errors,[]);
  } finally {dom.window.close();}
});
test('local source preview and fingerprint reset confirmation; invalid renewable coverage blocks export',async()=>{
  const {dom,w,$,change,confirm,errors}=await open();
  try {
    $('case').click();confirm();await settle();assert.equal($('dl').disabled,false);
    const file=new File(['%PDF-1.4\nTest-only source fixture'],'test-bill.pdf',{type:'application/pdf'});
    Object.defineProperty($('reviewfile'),'files',{value:[file],configurable:true});
    $('reviewfile').dispatchEvent(new w.Event('change',{bubbles:true}));await settle();
    assert.equal($('dl').disabled,true);assert.ok($('preview').querySelector('iframe'));assert.match($('sourceinfo').textContent,/test-bill.pdf/);
    confirm();await settle();assert.equal($('dl').disabled,false);
    const coverage=$('market').querySelector('input');coverage.value='1300';coverage.dispatchEvent(new w.Event('input',{bubbles:true}));await settle();
    assert.equal($('dl').disabled,true);assert.match($('issues').textContent,/exceeds/);
    coverage.value='100';coverage.dispatchEvent(new w.Event('input',{bubbles:true}));await settle();assert.equal($('dl').disabled,false);
    $('save').click();$('clear').click();$('restore').click();await settle();
    assert.equal($('market').querySelector('input').value,'100');assert.match($('sourceinfo').textContent,/test-bill.pdf/);
    assert.equal($('preview').querySelector('iframe'),null);
    change('electricity','solar');confirm();await settle();assert.equal($('dl').disabled,true);
    assert.deepEqual(errors,[]);
  } finally {dom.window.close();}
});
