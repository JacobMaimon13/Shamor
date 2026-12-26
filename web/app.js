'use strict';
const $=id=>document.getElementById(id);
const token=location.hash.slice(1);
history.replaceState(null,'',location.pathname);
let recording=null,stream=null,chunks=[],audio=null,audioURL=null,ticker=null,seconds=0,busy=false,ready=false,recordingActive=false;
let originalDraft='';
let setupPoll=null,setupState='not_installed',lastSetup=null,statusKey='waiting',statusVars=null,lang='en';
const TEXT_IDS=['tagline','localPill','eyebrow','introText','asideTitle','asideText','notice','setupTitle','setupIntro','setupHint','modelBase','modelSmall','modelMedium','recordTitle','recordHint','micHelp','fileLabel','transcriptLabel','sectionsHelpTitle','sectionsHelp','docTitle','emptyTitle','emptyText','approveLabel','exportHint','noSave','footer'];
const BUTTON_IDS=['installModel','cancelInstall','record','stop','transcribe','organize','export','print','clear'];
function t(key, vars){
  const table=I18N[lang]||I18N.en;
  let text=table[key]||I18N.en[key]||key;
  if(vars) text=text.replace(/\{(\w+)\}/g,(match,name)=>vars[name]==null?'':String(vars[name]));
  return text;
}
function show(key, vars){statusKey=key;statusVars=vars||null;$('status').textContent=t(key,statusVars);}
function formatBytes(value){
  if(value<1024)return t('bytes',{value});
  if(value<1024*1024)return t('kilobytes',{value:(value/1024).toFixed(1)});
  return t('megabytes',{value:(value/(1024*1024)).toFixed(1)});
}
function applyLanguage(){
  document.documentElement.lang=lang==='he'?'he':'en';
  document.documentElement.dir=lang==='he'?'rtl':'ltr';
  document.title=t('title');
  $('logoMark').textContent=t('logo');
  $('headline').innerHTML=t('headline');
  TEXT_IDS.forEach(id=>{const node=$(id);if(node)node.textContent=t(id);});
  BUTTON_IDS.forEach(id=>{const node=$(id);if(node)node.textContent=t(id);});
  $('transcript').placeholder=t('transcriptPlaceholder');
  $('langEn').classList.toggle('active',lang==='en');
  $('langHe').classList.toggle('active',lang==='he');
  $('langEn').setAttribute('aria-pressed',lang==='en'?'true':'false');
  $('langHe').setAttribute('aria-pressed',lang==='he'?'true':'false');
  if(!recordingActive)$('recordLabel').textContent=audio?t('recordingReady'):t('recordPrompt');
  else $('recordLabel').textContent=t('recordingNow');
  if(lastSetup)renderSetup(lastSetup);
  else $('modelStatus').textContent=t('modelChecking');
  if($('sections').children.length)$('draftLabel').textContent=$('approved').checked&&!$('export').disabled?t('approved'):t('awaitingReview');
  else $('draftLabel').textContent=t('draftNone');
  $('status').textContent=t(statusKey,statusVars);
  try{localStorage.setItem('shamor-lang',lang);}catch(e){}
}
function setLanguage(next){if(next!=='he'&&next!=='en')return;lang=next;applyLanguage();}
function setupBusy(){return setupState==='downloading'||setupState==='verifying';}
function buttons(){
  $('record').disabled=busy||recordingActive;
  $('stop').disabled=!recordingActive;
  $('file').disabled=busy||recordingActive;
  $('transcribe').disabled=busy||recordingActive||!audio||!ready||setupBusy();
  $('organize').disabled=busy||recordingActive;
  $('clear').disabled=busy||recordingActive;
  $('installModel').disabled=setupBusy();
  $('cancelInstall').hidden=!setupBusy();
  Array.from(document.querySelectorAll('input[name=modelChoice]')).forEach(input=>{input.disabled=setupBusy();});
}
function revokeApproval(){ $('approved').checked=false; $('export').disabled=true; $('print').disabled=true; if($('sections').children.length)$('draftLabel').textContent=t('awaitingReview'); }
async function api(path,body,type){
  const res=await fetch(path,{method:'POST',headers:{'X-Shamor-Token':token,'Content-Type':type},body});
  const data=await res.json();if(!res.ok)throw Error(data.error||t('processingFailed'));return data;
}
async function task(key,fn){busy=true;buttons();show(key);try{await fn();}catch(e){show('genericError');$('status').textContent=e.message||t('genericError');statusKey='genericError';statusVars=null;}finally{busy=false;buttons();}}
function selectedModel(){
  const chosen=document.querySelector('input[name=modelChoice]:checked');
  return chosen?chosen.value:'small';
}
function renderSetup(data){
  lastSetup=data;
  const setup=data.setup||{};
  setupState=setup.state|| (data.ready?'ready':'not_installed');
  ready=!!data.ready;
  const card=$('setupCard');
  card.hidden=setupState==='ready'&&ready;
  $('setupState').textContent=t('state_'+setupState)||setupState;
  const modelSuffix=setup.installed_model?' · '+setup.installed_model:'';
  if(setupState==='ready') $('modelStatus').textContent=t('modelReady',{model:modelSuffix});
  else if(setupState==='downloading') $('modelStatus').textContent=t('modelDownloading');
  else if(setupState==='verifying') $('modelStatus').textContent=t('modelVerifying');
  else if(setupState==='failed') $('modelStatus').textContent=ready?t('modelFailedKeep'):t('modelFailed');
  else $('modelStatus').textContent=t('modelMissing');
  let detail=t('setupChoose');
  if(setupState==='downloading'){
    const progress=setup.progress||{};
    if(progress.bytes_done!=null&&progress.bytes_total) detail=t('downloadedBoth',{done:formatBytes(progress.bytes_done),total:formatBytes(progress.bytes_total)});
    else if(progress.bytes_done!=null) detail=t('downloadedOnly',{done:formatBytes(progress.bytes_done)});
    else detail=t('downloadStarted');
  }else if(setupState==='verifying') detail=t('verifyingDetail');
  else if(setupState==='failed') detail=t('failedDetail',{error:setup.error||t('modelFailed'),kept:ready?' '+t('keptModel'):''});
  else if(setupState==='ready') detail=t('readyDetail');
  $('setupDetail').textContent=detail;
  if(setupState==='downloading'||setupState==='verifying'){
    if(!setupPoll)setupPoll=setInterval(refreshStatus,700);
  }else if(setupPoll){
    clearInterval(setupPoll);setupPoll=null;
  }
  buttons();
}
async function refreshStatus(){
  const res=await fetch('/api/status',{headers:{'X-Shamor-Token':token}});
  if(!res.ok)throw Error();
  const data=await res.json();
  const wasBusy=setupBusy();
  renderSetup(data);
  if(wasBusy&&!setupBusy()){
    if(data.ready)show('readyToUse');
    else show('setupFailedStatus',{error:(data.setup||{}).error||t('modelFailed')});
  }
  return data;
}
function setAudio(blob){if(audioURL)URL.revokeObjectURL(audioURL);audio=blob;audioURL=URL.createObjectURL(blob);$('playback').src=audioURL;$('playback').hidden=false;buttons();}
function releaseStream(){if(stream)stream.getTracks().forEach(track=>track.stop());stream=null;}
function stopRecording(){if(recording&&recording.state==='recording')recording.stop();}
function recorderOptions(streamTracks){
  const candidates=['audio/webm;codecs=opus','audio/webm','audio/mp4'];
  const mime=candidates.find(type=>window.MediaRecorder&&MediaRecorder.isTypeSupported(type));
  return mime?{mimeType:mime}:undefined;
}
function micFailure(error){
  const name=error&&error.name;
  if(name==='NotAllowedError'||name==='PermissionDeniedError'||name==='SecurityError')return 'micBlocked';
  if(name==='NotFoundError'||name==='DevicesNotFoundError')return 'micMissing';
  if(name==='NotReadableError'||name==='TrackStartError'||name==='AbortError')return 'micBusy';
  show('micError',{reason:name||'unknown'});
  return null;
}
$('record').onclick=async()=>{
  if(!navigator.mediaDevices||!navigator.mediaDevices.getUserMedia||!window.MediaRecorder){show('recordingUnavailable');return;}
  if(($('transcript').value||audio)&&!confirm(t('confirmNew')))return;
  try{
    stream=await navigator.mediaDevices.getUserMedia({audio:{echoCancellation:true,noiseSuppression:true}});
  }catch(error){
    releaseStream();recordingActive=false;buttons();
    const key=micFailure(error);if(key)show(key);
    return;
  }
  try{
    clearSession();
    chunks=[];recording=new MediaRecorder(stream,recorderOptions());recordingActive=true;seconds=0;
    recording.ondataavailable=event=>{if(event.data.size)chunks.push(event.data);if(chunks.reduce((sum,blob)=>sum+blob.size,0)>60*1024*1024)stopRecording();};
    recording.onstop=()=>{
      clearInterval(ticker);releaseStream();
      const blob=new Blob(chunks,{type:recording.mimeType||'audio/webm'});chunks=[];recordingActive=false;
      setAudio(blob);$('recordLabel').textContent=t('recordingReady');document.body.classList.remove('recording');show('recordingSaved');buttons();
    };
    recording.onerror=()=>{stopRecording();show('recordingFailed');};
    recording.start(1000);document.body.classList.add('recording');$('recordLabel').textContent=t('recordingNow');buttons();show('recordingActive');
    ticker=setInterval(()=>{seconds++;$('timer').textContent=String(Math.floor(seconds/60)).padStart(2,'0')+':'+String(seconds%60).padStart(2,'0');if(seconds>=600)stopRecording();},1000);
  }catch(error){
    clearInterval(ticker);releaseStream();recording=null;recordingActive=false;document.body.classList.remove('recording');buttons();
    const key=micFailure(error);if(key)show(key);
  }
};
$('stop').onclick=stopRecording;
$('file').onchange=()=>{const file=$('file').files[0];if(!file)return;if(file.size>64*1024*1024||!file.size){show('fileTooBig');$('file').value='';return;}
if(($('transcript').value||audio)&&!confirm(t('confirmReplace'))){$('file').value='';return;}
clearSession();setAudio(file);show('fileReady');};
$('transcribe').onclick=()=>task('transcribing',async()=>{
  const data=await api('/api/transcribe',audio,'application/octet-stream');$('transcript').value=data.text;clearDraft();
  const review=data.segments.filter(segment=>segment.review);
  $('uncertain').textContent=review.length?t('reviewSegments',{ranges:review.map(segment=>`${segment.start}–${segment.end}`).join(', ')}):'';
  show(data.text?'transcriptReady':'noSpeech');
});
$('organize').onclick=()=>task('organizing',async()=>{
  if($('sections').children.length&&!confirm(t('confirmReplaceDraft'))){show('draftKept');return;}
  const data=await api('/api/organize',JSON.stringify({text:$('transcript').value}),'application/json');clearDraft();
  data.sections.forEach(section=>{const heading=document.createElement('h3');heading.textContent=section.title;const area=document.createElement('textarea');area.value=section.text;area.rows=4;area.setAttribute('aria-label',section.title);area.dataset.title=section.title;area.oninput=revokeApproval;$('sections').append(heading,area);});
  originalDraft=$('transcript').value;$('empty').hidden=true;$('approved').disabled=false;revokeApproval();show('draftReady');
});
$('installModel').onclick=()=>task('installing',async()=>{
  await api('/api/setup',JSON.stringify({model:selectedModel()}),'application/json');
  await refreshStatus();
  show('installRunning');
});
$('cancelInstall').onclick=()=>task('cancelling',async()=>{
  await api('/api/setup/cancel','{}','application/json');
  await refreshStatus();
});
$('transcript').oninput=()=>{if($('sections').children.length){revokeApproval();$('approved').disabled=true;show('transcriptChanged');}};
$('approved').onchange=()=>{const approved=$('approved').checked&&originalDraft===$('transcript').value;$('export').disabled=!approved;$('print').disabled=!approved;$('draftLabel').textContent=approved?t('approved'):t('awaitingReview');};
function summary(){return Array.from($('sections').querySelectorAll('textarea')).map(area=>({title:area.dataset.title,text:area.value}));}
$('export').onclick=()=>{if(!$('approved').checked)return;const text=t('exportHeader')+'\n\n'+summary().map(section=>section.title+'\n'+section.text).join('\n\n');const url=URL.createObjectURL(new Blob(['\uFEFF'+text],{type:'text/plain;charset=utf-8'}));const link=document.createElement('a');link.href=url;link.download='shamor-note.txt';link.click();setTimeout(()=>URL.revokeObjectURL(url),1000);show('exported');};
$('print').onclick=()=>{if(!$('approved').checked)return;document.querySelector('.printdoc')?.remove();const doc=document.createElement('article');doc.className='printdoc';const title=document.createElement('h1');title.textContent=t('printedTitle');doc.append(title);summary().forEach(section=>{const heading=document.createElement('h2');heading.textContent=section.title;const paragraph=document.createElement('p');paragraph.textContent=section.text;doc.append(heading,paragraph);});document.body.append(doc);window.print();doc.remove();};
function clearDraft(){$('sections').replaceChildren();$('empty').hidden=false;$('approved').disabled=true;revokeApproval();$('draftLabel').textContent=t('draftNone');originalDraft='';document.querySelector('.printdoc')?.remove();}
function clearSession(){if(audioURL)URL.revokeObjectURL(audioURL);audio=null;audioURL=null;$('playback').pause();$('playback').removeAttribute('src');$('playback').load();$('playback').hidden=true;$('transcript').value='';$('file').value='';$('uncertain').textContent='';$('timer').textContent='00:00';$('recordLabel').textContent=t('recordPrompt');clearDraft();buttons();}
$('clear').onclick=()=>{if(confirm(t('confirmClear'))){clearSession();show('cleared');}};
$('langEn').onclick=()=>setLanguage('en');
$('langHe').onclick=()=>setLanguage('he');
window.addEventListener('beforeunload',event=>{if(audio||$('transcript').value||recordingActive){event.preventDefault();event.returnValue='';}});
try{const saved=localStorage.getItem('shamor-lang');if(saved==='he'||saved==='en')lang=saved;}catch(e){}
applyLanguage();
(async()=>{try{const data=await refreshStatus();if(data.ready)show('readyToUse');else if((data.setup||{}).state==='failed')show('setupFailedStatus',{error:data.setup.error||t('modelFailed')});else show('textOnly');}catch{$('modelStatus').textContent=t('connectionDown');show('openViaStart');}buttons();})();
