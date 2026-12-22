'use strict';
const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)],el=$('main'),modal=$('dialog');
let token='',data,tab=0,timer;
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt()+';');
const btn=(cmd,label,cl='')=>'<button type="button" class="'+cl+'" data-cmd="'+esc(cmd)+'">'+esc(label)+'</button>';
const tag=(s,w=false)=>'<span class="tag '+(w?'warm':'')+'">'+esc(s)+'</span>';
const field=(key,l,v='')=>'<label for="'+key+'">'+l+'</label><input id="'+key+'" value="'+esc(v)+'">';
const pages=['工作台','成員管理','會議紀錄','專案記憶','備份','決策簿'];
function notify(s){clearTimeout(timer);if(modal.open){$('#err').textContent=s;return}$('output').textContent=s;$('output').hidden=false;timer=setTimeout(()=>$('output').hidden=true,5000)}
function popup(title,body){modal.scrollTop=0;modal.innerHTML='<div class="row"><h2>'+esc(title)+'</h2>'+btn('close','關閉')+'</div>'+body+'<p id="err" class="error"></p>';if(!modal.open)modal.showModal()}
async function api(op,args={}){let resp=await fetch('/api',{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify({op,...args})});const r=await resp.json();if(!resp.ok)throw Error(r.error||'操作失敗');return r}
$('#signin').onsubmit=async ev=>{ev.preventDefault();token=$('form input').value;try{await render()}catch(err){token='';notify(err.message)}};
$('#exit').onclick=()=>location.reload();
const chosen=()=>all('.seat:checked').map(a=>a.value);
function jobs(){return data.jobs.slice(0,8).map(j=>'<button class="job" data-cmd="job:'+esc(j.id)+'"><span class="row"><small>'+esc(j.num)+(j.environment?.mode==='demo'?'　示範':'')+'</small>'+tag(j.status,j.state!=='done')+'</span><span class="cut">'+esc(j.topic.split('\n')[0])+'</span></button>').join('')||'<div class="empty"><img src="/synedria.svg" alt="Nyx"><small>NYX　/　議會夜梟</small>尚無任務。確認第一場會議後，這裡會顯示進度。</div>'}
function dashboard(){return '<div class="banner"><div><small>執行環境</small><div class="number">'+(data.environment.mode==='demo'?'示範模式 · 不呼叫模型':data.live?'正式模式 · 確認後可能計費':'預演 · 不呼叫模型')+'</div></div>'+[['可選成員',data.agents.filter(a=>a.line&&a.enabled).length],['歷史會議',data.meetings.length],['排隊或執行',data.jobs.filter(j=>['queued','calling'].includes(j.state)).length]].map(([l,n])=>'<div><small>'+l+'</small><div class="number"><strong>'+n+'</strong></div></div>').join('')+'</div><div class="split"><section><h2>新增會議</h2><div class="presets">'+data.templates.map((t,i)=>btn('template:'+i,t.name)).join('')+'</div><label>議題</label><textarea id="topic" maxlength="400" placeholder="輸入問題、已知條件與希望取得的結果"></textarea><label>討論方式</label><select id="mode">'+['快議','圓桌','盲評','辯論','分工'].map(x=>'<option>'+x+'</option>').join('')+'</select><p id="modehint"></p><label>參與成員 · 按勾選順序排席</label><div id="seats">'+data.agents.filter(a=>a.enabled&&a.line).map(a=>'<label class="chip"><input type="checkbox" class="seat" value="'+esc(a.name)+'" '+((data.preferences.seats||['Claude','Codex','Gemini','Grok']).includes(a.name)?'checked':'')+'>'+esc(a.name)+'</label>').join('')+'</div><p id="order"></p><div class="actions">'+btn('auto','推薦快議成員')+btn('preview','預覽會議','primary')+'</div><p id="why"></p></section><section><div class="row"><h2>議會動態</h2>'+btn('refresh','更新')+'</div><div id="jobs">'+jobs()+'</div></section></div>'}
let order=[];
function showorder(){let m=$('#mode').value;$('#modehint').textContent=({快議:'各自提案，首席總結',圓桌:'具名交叉評論，首席總結',盲評:'至少三個不同後端，排除自評',辯論:'四席依序為正方、反方、查核、裁決',分工:'首席拆解及整合，末席驗收'})[m];$('#order').textContent=order.join(' → ')}
function agents(){return '<div class="row"><p>管理角色、行為與開會權限。</p>'+btn('new','新增成員','primary')+'</div><div class="grid">'+data.agents.map((a,i)=>'<article><div class="row"><span class="avatar">'+esc(a.name.slice(0,2).toUpperCase())+'</span>'+tag(a.enabled?(a.line?'可開會':'僅 CLI'):'停用',!a.enabled)+'</div><h2>'+esc(a.name)+'</h2><b>'+esc(a.role)+'</b><p>'+esc(a.personality)+'</p><div class="sub"><small>'+esc(a.adapter+' '+a.model)+'</small><div class="actions">'+btn('edit:'+i,'編輯')+btn('clone:'+i,'建立分身')+'</div></div></article>').join('')+'</div>'}
function history(){return '<section><input id="search" placeholder="用議題或會議 ID 搜尋">'+data.meetings.map(a=>'<button class="job" data-cmd="read:'+esc(a.id)+'"><small>'+esc(a.ts)+' UTC　'+a.count+' 則　'+esc(a.id)+'</small><span class="cut">'+esc(a.title)+'</span></button>').join('')+'</section>'}
function memories(){return '<section class="lookup"><h2>知識檢索</h2><div><input id="query" placeholder="搜尋核准記憶與文件段落">'+btn('lookup','搜尋')+'</div><div id="hits"></div></section><div class="row"><p>核准前請核對來源及目前生效的版本。</p>'+btn('add','新增候選','primary')+'</div><div class="grid">'+data.memories.map((a,i)=>'<article><div class="row"><b>M'+a.id+'</b>'+tag(({approved:'核准',candidate:'候選',revoked:'已撤銷',rejected:'已拒絕'})[a.status],a.status!='approved')+'</div><small>'+esc(a.key)+'</small><pre>'+esc(a.body)+'</pre><p>'+esc(a.origin)+' · 來源 '+(a.ref??'本人')+' · 版本 '+a.version+(a.until?' · 到期 '+esc(a.until):'')+'</p><div class="actions">'+(a.status==='candidate'?(a.key.startsWith('draft.')?'請先在 CLI 正式命名':(a.version===a.expected?btn('approve:'+i,'核准'):btn('rebase:'+i,'重新綁定')))+btn('reject:'+i,'拒絕'):a.status==='approved'?btn('revoke:'+i,'撤銷'):'')+'</div></article>').join('')+'</div>'}
function backups(){return '<section><h2>本機還原點</h2><p>服務每兩分鐘檢查一次，距上次快照滿一小時且佇列空閒時備份。保留最近 48 份自動備份，手動備份另存。請另外保存一份離機副本。</p>'+btn('backup','立即備份','primary')+data.backups.map(b=>'<div class="sub">'+esc(new Date(b.ts*1000).toLocaleString())+'<br><code>'+esc(b.name)+'</code></div>').join('')+'</section>'}
async function render(){data=await api('state');document.body.classList.add('signed');$('#exit').hidden=false;$('nav').innerHTML=pages.map((p,i)=>btn('tab:'+i,p,i===tab?'on':'').replace('>'+p,'>'+icon(i)+p)).join('');el.innerHTML='<small>'+esc(data.preferences.assistant||'Synedria')+'　 /　 '+esc(data.project)+'　 /　 私人工作區</small><h1>'+pages[tab]+'</h1>'+[dashboard,agents,history,memories,backups,ledger][tab]();if(!tab){order=chosen();if(data.preferences.seats){order=data.preferences.seats.filter(x=>order.includes(x));$('#mode').value=data.preferences.discussion||'快議'}showorder();$('#mode').onchange=showorder;all('.seat').forEach(a=>a.onchange=()=>{order=order.filter(x=>x!==a.value);if(a.checked)order.push(a.value);showorder()})}if(tab===2)$('#search').oninput=()=>all('.job').forEach(n=>n.hidden=!n.textContent.toLowerCase().includes($('#search').value.toLowerCase()))}
let editing=null,source=null;
async function command(text){const r=await api('command',{text});if(!r)return;const opts=r.quickReply?.items||[];popup('會議確認', (r.text.match(/^已受理 ([0-9a-f]{16})/)?btn('watch:'+r.text.split(' ')[1].slice(0,16),'進入即時議會','primary'):'')+'<pre>'+esc(r.text)+'</pre><div class="actions">'+opts.map(o=>btn('cmd:'+o.action.data.slice(4),o.action.label)).join('')+'</div>')}
async function action(op,id){
 if(op==='watch')return watch(id);
 if(op==='decide')return decide(id);
 if(op==='saveDecision'){
   const payload=Object.fromEntries(labels.map((l,i)=>[l,$('#dec'+i).value]));
   await api('decision',{...payload,id,version:decisionRev});
   modal.close();tab=5;await render();return notify('已送審，核准後才能帶入會議')
 }
 if(op==='follow'){
   const r=await api('panel',{id});
   modal.close();tab=0;await render();
   $('#topic').value=('請檢驗前場結論並指出反例。前場 '+id+' 原題節錄：'+r.topic.slice(0,100)+'\n結論節錄：'+(r.turns[r.turns.length-1]?.[1]||'').slice(0,210)).slice(0,400);
   $('#topic').focus();return notify('請檢閱節錄，可改選成員後另開新場')
 }
 if(op==='close')return modal.close();
 if(op==='tab'){tab=+id;return render()}
 if(op==='refresh'){data=await api('state');if(!$('#jobs'))return;$('#jobs').innerHTML=jobs();$('.banner').outerHTML=dashboard().split('<div class="split">')[0];return}
 if(op==='template'){
   const t=data.templates[id],seats=all('.seat');
   if(!t.agents.every(n=>seats.some(s=>s.value===n)))throw Error('缺少範本所需成員，請先啟用');
   order=t.agents.slice();seats.forEach(s=>s.checked=order.includes(s.value));$('#mode').value=t.mode;showorder();
   $('#why').textContent=t.brief;
   if(!$('#topic').value)$('#topic').placeholder=t.brief;
   return
 }
 if(op==='lookup'){const r=await api('search',{query:$('#query').value});$('#hits').innerHTML=r.map(m=>'<div class="sub"><b>M'+m.id+' · '+esc(m.key)+'</b><pre>'+esc(m.content)+'</pre></div>').join('')||'沒有符合的核准內容';return}
 if(op==='auto'){const rows=await api('choose',{topic:$('#topic').value,limit:5});order=rows.map(x=>x.name);all('.seat').forEach(a=>a.checked=order.includes(a.value));$('#mode').value='快議';showorder();$('#why').textContent=rows.map(x=>x.name+' · '+x.why).join(' / ');return}
 if(op==='preview'){if(!$('#topic').value.trim()||order.length<2)throw Error('請填議題並選擇至少兩席');return command($('#mode').value+' @'+order.join(',')+' '+$('#topic').value.trim())}
 if(op==='cmd'){await command(id);await render();return}
 if(op==='job'){let j=data.jobs.find(x=>x.id===id);if(['queued','calling'].includes(j.state))return watch(id);const audit=j.state==='done'?await api('audit',{id}):null;return popup(j.num+' · '+j.status,'<p>'+esc(j.environment?.mode==='demo'?'模擬結果 · 未呼叫模型':'')+'</p><pre>'+esc(j.topic)+'</pre><small>'+esc(id)+'</small><p>結構檢查，無外部事實查核</p>'+Object.entries(j.checks).map(([key,v])=>'<p>'+(v?'✓ ':'待查 ')+esc(key)+'</p>').join('')+(audit?.metrics?.length?'<table><tr><th>成員</th><th>耗時</th><th>字元</th><th>嘗試</th></tr>'+audit.metrics.map(m=>'<tr><td>'+esc(m.who)+'</td><td>'+(m.elapsed_ms/1000).toFixed(2)+' s</td><td>'+esc(m.chars)+'</td><td>'+esc(m.attempts)+'</td></tr>').join('')+'</table>':'')+(audit?.evidence||[]).map(x=>'<p>'+esc('M'+x.id+' · '+(x.matched?'原文吻合':'引文待查')+' · '+x.quote)+'</p>').join('')+(j.state==='done'?btn('read:'+id,'開啟發言')+btn('watch:'+id,'議會回放')+btn('decide:'+id,'記錄決策','primary')+btn('cmd:延續 '+id,'延續')+btn('cmd:轉辯論 '+id,'轉辯論'):''))}
 if(op==='read'){let rows=await api('read',{id});popup('會議 '+id,rows.map((r,i)=>'<details '+(i===rows.length-1?'open':'')+'><summary>'+esc(r.who)+' · '+esc(r.time)+' UTC</summary><div class="doc">'+markdown(r.text)+'</div>'+(r.who!=='User'&&r.published?btn('extract:'+i,'摘錄為候選'):'')+'</details>').join(''));source=rows;return}
 if(['edit','new','clone'].includes(op)){
 let a=data.agents[id]||{name:'',adapter:'Claude',model:'',role:'',personality:'',enabled:false,line:false,endpoint:''};editing=op==='edit'?a:null;
 if(!editing&&['chat','plugin'].includes(a.adapter))throw Error('自訂 API 分身請從 Mac CLI 新增，避免金鑰錯綁');
 popup(editing?'編輯成員':'新增 Agent',field('name','英文 ID',editing?a.name:'')+'<label>模型介面</label><select id="adapter">'+['Claude','Codex','Gemini','Grok','chat','plugin'].map(x=>'<option '+(a.adapter===x?'selected':'')+' '+(['chat','plugin'].includes(x)?'disabled':'')+'>'+x+'</option>').join('')+'</select>'+field('model','模型 ID（Gemini 或 API）',a.model)+field('role','專業角色',a.role)+'<label>個性與行為</label><textarea id="personality">'+esc(a.personality)+'</textarea><label><input id="enabled" type="checkbox" '+(editing&&a.enabled?'checked':'')+'> 啟用</label><label><input type="checkbox" id="line" '+(editing&&a.line?'checked':'')+'> 允許通訊入口與 Studio 開會</label><p>自訂供應商網址及金鑰請在 終端機設定。</p>'+btn('save','儲存','primary'));$('#name').disabled=$('#adapter').disabled=!!editing;return}
 if(op==='save'){let obj={endpoint:editing?.endpoint||''};for(let key of ['name','adapter','model','role','personality'])obj[key]=$('#'+key).value.trim();for(let key of ['enabled','line'])obj[key]=$('#'+key).checked;await api('agent',{data:obj,old:editing})}
 if(op==='add'||op==='extract'){const r=op==='extract'?source[id]:null;popup('送交人工審核',field('key','事實鍵，例如 team.kimi.trial')+'<label>內容（摘錄需為原文連續片段）</label><textarea id="body" maxlength="600">'+esc(r?.text.slice(0,600))+'</textarea>'+btn('candidate:'+(r?.seq||0),'送審','primary'));return}
 if(op==='candidate'){await api('candidate',{key:$('#key').value,body:$('#body').value,seq:+id||null})}
 if(['approve','reject','rebase','revoke'].includes(op)){const a=data.memories[id],old=data.memories.find(x=>x.key===a.key&&x.status==='approved');if(!confirm(({approve:'核准',reject:'拒絕',rebase:'重新綁定',revoke:'撤銷'})[op]+' M'+a.id+'？\n'+a.body+(old?'\n現行版本 M'+old.id+' '+old.body:'')))return;await api('review',{...a,action:op})}
 if(op==='backup')await api('backup');
 modal.close();await render();notify('已完成')
}
document.addEventListener('click',async ev=>{const b=ev.target.closest('[data-cmd]');if(!b)return;b.disabled=true;let [op,...args]=b.dataset.cmd.split(':');try{await action(op,args.join(':'))}catch(e){notify(e.message)}finally{b.disabled=false}})
function icon(i){
 const d=['M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z','M3 20v-2a5 5 0 0 1 5-5h2a5 5 0 0 1 5 5v2 M13 7a4 4 0 1 1-8 0a4 4 0 1 1 8 0 M16 4q6 3 0 6 M17 13q5 1 4 7','M3 4v6h6 M3 10a9 9 0 1 1 1 7 M12 7v6l4 2','M5 3h14v18l-7-5-7 5z','M3 6a9 3 0 1 0 18 0a9 3 0 1 0-18 0 M3 6v12a9 3 0 0 0 18 0V6 M3 12a9 3 0 0 0 18 0','M4 3h16v18H4z M7 8h10 M7 13l3 3 6-6'][i];
 return '<svg aria-hidden="true" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.65" stroke-linejoin="round"><path d="'+d+'"/></svg>'
}
function markdown(raw){
 const lines=String(raw).split(/\r?\n/),html=[];
 const fmt=x=>esc(x).replace(/\*\*([^*]+)\*\*/g,'<strong>$1</strong>').replace(/`([^`]+)`/g,'<code>$1</code>');
 const cells=x=>x.trim().replace(/^\||\|$/g,'').split('|').map(c=>c.trim());
 for(let i=0;i<lines.length;i++){
  let t=lines[i].trim();
  if(t.startsWith('```')){let c=[];while(++i<lines.length&&!lines[i].trim().startsWith('```'))c.push(lines[i]);html.push('<pre>'+esc(c.join('\n'))+'</pre>');continue}
  if(t.includes('|')&&lines[i+1]?.includes('|')&&cells(lines[i+1]).every(x=>/^:?-{2,}:?$/.test(x))){
   const tr=(s,k)=>'<tr>'+cells(s).map(x=>'<'+k+'>'+fmt(x)+'</'+k+'>').join('')+'</tr>';
   html.push('<div class="scroll"><table>'+tr(t,'th'));i++;
   while(lines[i+1]?.includes('|'))html.push(tr(lines[++i],'td'));
   html.push('</table></div>');continue
  }
  if(/^#{1,6} /.test(t))html.push('<h3>'+fmt(t.replace(/^#+ /,''))+'</h3>');
  else if(/^---+$/.test(t))html.push('<hr>');
  else if(t)html.push('<p>'+fmt(t.replace(/^[-*] /,'• '))+'</p>');
 }
 return html.join('')
}

setInterval(()=>{if(token&&tab===0&&!modal.open&&$('#jobs')&&data.jobs.some(j=>['queued','calling'].includes(j.state)))action('refresh').catch(()=>{})},1800)

const labels=['決策','理由','異議與替代','前提','複查日','結果'];
let decisionRev;
function unpack(body){
 return Object.fromEntries(body.split('\n').map(line=>{const i=line.indexOf('：');return [line.slice(0,i),line.slice(i+1)]}))
}
function ledger(){
 const list=data.memories.filter(m=>/^decision\.[a-f0-9]{16}$/.test(m.key));
 const today=new Date().toISOString().slice(0,10);
 return '<div class="banner"><div><small>DECISION MEMORY</small><h2>保留決策，也保留當時的理由。</h2>在已完成的議會選擇「記錄決策」。核准後可供後續會議引用。</div></div>'+
 '<input id="findDecision" placeholder="搜尋決策、理由、異議或會議 ID">'+
 (list.map(m=>{
 const d=unpack(m.body),sid=m.key.slice(9),i=data.memories.indexOf(m),active=m.status==='approved',draft=m.status==='candidate';
 return '<article class="decision"><div class="row"><small>M'+m.id+'　'+esc(sid)+(m.base?'　承接 M'+m.base:'')+'</small>'+tag(({approved:'已核准',candidate:'待審',rejected:'已拒絕',revoked:'已撤銷'})[m.status],!active)+'</div><h2>'+esc(d.決策||m.body)+'</h2>'+
 labels.slice(1).filter(l=>d[l]).map(l=>'<div class="fact"><b>'+l+'</b><span>'+esc(d[l])+'</span></div>').join('')+
 (active&&d.複查日&&d.複查日<=today?tag('已到複查日',true):'')+
 '<p>'+esc(m.reviewer||'本人建議')+'　'+esc(m.at||'')+'</p><div class="actions">'+btn('read:'+sid,'查閱原會議')+(draft?(m.version===m.expected?btn('approve:'+i,'核准','primary'):btn('rebase:'+i,'重新綁定'))+btn('reject:'+i,'拒絕'):active?btn('decide:'+sid,'更新結果或修訂')+btn('revoke:'+i,'撤銷'):'')+'</div></article>'
 }).join('')||'<p>目前沒有決策紀錄。</p>')
}
document.addEventListener('input',e=>{if(e.target.id==='findDecision')all('.decision').forEach(n=>n.hidden=!n.textContent.toLowerCase().includes(e.target.value.toLowerCase()))});
async function decide(id){
 const r=await api('panel',{id});
 if(r.state!=='done')throw Error('會議尚未完成');
 data=await api('state');
 const group=data.memories.filter(m=>m.key==='decision.'+id);
 decisionRev=group[0]?.version||0;
 const prev=unpack(group.find(m=>m.status==='approved')?.body||'');
 popup('記錄決策','<small>'+esc(id)+'</small><details><summary>核對主持結論</summary>'+markdown(r.turns[r.turns.length-1][1])+'</details><p>由你填寫，送審後仍需人工核准。每場維護一條版本鏈，含標籤共限 600 字。</p>'+labels.map((l,i)=>field('dec'+i,l+(i<2?' *':''),prev[l]||'')).join('')+'<div class="actions">'+btn('saveDecision:'+id,'送交決策簿','primary')+'</div>');
 $('#dec4').type='date'
}
async function watch(id){
 popup('即時議會','<div id="council"><small>LIVE COUNCIL　/　'+esc(id)+'</small><p id="issue"></p><section id="stage" aria-live="polite"></section><div class="actions" id="controls"></div><div id="notes"></div><pre id="partial" hidden></pre><div id="feed"></div></div>');
 const root=$('#council'),current=()=>modal.open&&root.isConnected;
 let state,busy=false,previous='';
 async function change(action){
   if(busy||!state)return;
   const text=$('#extra')?.value.trim()||'';
   if(action==='note'&&(!text||!confirm('補充將從第 '+((state.live.cursor||0)+1)+' 席起分享給所有後續席位，可能出現在報告中。確認送出？\n'+text)))return;
   busy=true;
   try{
     await api('control',{id,action,guard:state.live.guard||0,version:state.live.version||0,text,share:true});
     if(current()){if(action==='note')$('#extra').value='';$('#err').textContent=''}
   }catch(e){if(current())notify(e.message)}
   finally{busy=false;previous='';tick()}
 }
 let cycle=0;
 async function tick(){
   if(!current()||busy)return;
   const call=++cycle;
   try{
    const r=await api('panel',{id});
    if(!current()||call!==cycle||busy)return;
    state=r;
    const live=r.live,ongoing=['queued','calling'].includes(r.state),paused=live.paused,can=ongoing&&(live.cursor||0)<r.total;
    $('#issue').textContent=r.topic;
    $('#stage').innerHTML='<div class="row">'+tag((r.environment.mode==='demo'?'示範　':'')+r.status)+(paused&&r.state==='calling'?tag('本席完成後暫停',true):'')+'<b>'+r.turns.length+' / '+r.total+'</b></div><progress value="'+r.turns.length+'" max="'+r.total+'"></progress><small>每席完成後更新　'+(r.blind?'盲評期間關閉補充':'')+'</small>';
    $('#partial').hidden=!r.partial;
    $('#partial').textContent='串流草稿 · 尚未完成\n'+r.partial;
    const key=[can,paused,r.state,r.blind].join('/');
    if(key!==previous){
     const keep=$('#extra')?.value||'';
     $('#controls').innerHTML=can?'<button id="toggle">'+(paused?'繼續議會':'下一席前暫停')+'</button>'+(r.blind?'':'<input id="extra" maxlength="400" placeholder="補充資料或指定後續成員回應"><button id="sendNote">確認補充</button>'):r.state==='done'?btn('decide:'+id,'記錄決策','primary')+btn('follow:'+id,'邀請其他成員另議')+btn('read:'+id,'完整發言'):'';
     if($('#toggle'))$('#toggle').onclick=()=>change(paused?'resume':'pause');
     if($('#extra')){$('#extra').value=keep;$('#sendNote').onclick=()=>change('note')}
     previous=key
    }
    $('#notes').innerHTML=(live.notes||[]).map(a=>'<p>主席補充 · 第 '+a.start+' 席起　'+esc(a.text)+'</p>').join('');
    const feed=$('#feed');
    if(feed.childElementCount!==r.turns.length)feed.innerHTML=r.turns.map(([name,text,ts],i)=>'<article><small>0'+(i+1)+'　'+esc(name)+'　'+esc(r.steps[i]?.[1]||'')+'　'+esc(ts)+' UTC</small><div class="doc">'+markdown(text)+'</div></article>').reverse().join('');
    if(!ongoing)return
   }catch(e){if(current())notify(e.message);return}
   if(current()&&call===cycle)setTimeout(tick,950)
 }
 await tick()
}
