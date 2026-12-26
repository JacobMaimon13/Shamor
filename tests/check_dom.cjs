const {JSDOM}=require('jsdom');
const fs=require('fs');
const assert=require('node:assert/strict');
(async()=>{
const root=process.env.CLINIC_SOURCE;
const dom=new JSDOM(fs.readFileSync(root+'/web/index.html','utf8'),{url:process.env.CLINIC_URL,runScripts:'outside-only'});
const w=dom.window;
w.fetch=(url,options={})=>fetch(new URL(url,w.location.href),{...options,headers:{Origin:w.location.origin,...options.headers}});
w.confirm=()=>true;w.HTMLMediaElement.prototype.pause=()=>{};w.HTMLMediaElement.prototype.load=()=>{};
w.eval(fs.readFileSync(root+'/web/i18n.js','utf8')+'\n'+fs.readFileSync(root+'/web/app.js','utf8'));
const $=id=>w.document.getElementById(id);
async function until(fn){for(let i=0;i<100;i++){if(fn())return;await new Promise(r=>setTimeout(r,20));}throw Error('Timed out');}
await until(()=>/model|מודל/i.test($('modelStatus').textContent));
if(!$('setupCard').hidden){assert.equal($('installModel').disabled,false);}
$('transcript').value='נושא: לא הוחלט לשתף את הקובץ. החלטות: ללא שינוי. משימות: טרם נקבע מועד.';
$('organize').click();
await until(()=>$('sections').querySelectorAll('textarea').length===3);
assert.equal($('sections').querySelector('textarea').value,'לא הוחלט לשתף את הקובץ.');
assert.equal($('export').disabled,true);
$('approved').checked=true;$('approved').dispatchEvent(new w.Event('change'));
assert.equal($('export').disabled,false);
$('sections').querySelector('textarea').dispatchEvent(new w.Event('input'));
assert.equal($('export').disabled,true);
$('approved').checked=true;$('approved').dispatchEvent(new w.Event('change'));
$('transcript').value='תיקון';$('transcript').dispatchEvent(new w.Event('input'));
assert.equal($('approved').disabled,true);assert.equal($('export').disabled,true);
$('clear').click();assert.equal($('transcript').value,'');assert.equal($('sections').children.length,0);
console.log('PASS: DOM + real API integration; Hebrew sections, approval, edit invalidation, transcript invalidation, clear.');
w.close();
})().catch(e=>{console.error(e);process.exit(1);});
