'use strict';
const $=s=>document.querySelector(s),all=s=>[...document.querySelectorAll(s)],el=$('main'),modal=$('dialog');
let token='',data,tab=0,timer;
const esc=s=>String(s??'').replace(/[&<>"']/g,c=>'&#'+c.charCodeAt()+';');
const btn=(cmd,label,cl='')=>'<button type="button" class="'+cl+'" data-cmd="'+esc(cmd)+'">'+esc(label)+'</button>';
const tag=(s,w=false)=>'<span class="tag '+(w?'warm':'')+'">'+esc(s)+'</span>';
const field=(key,l,v='')=>'<label for="'+key+'">'+l+'</label><input id="'+key+'" value="'+esc(v)+'">';
const pages=['工作台','成員管理','會議紀錄','專案記憶','備份','決策簿','事故案件','監控中心','議會營運'];
function notify(s){clearTimeout(timer);if(modal.open){$('#err').textContent=s;return}$('output').textContent=s;$('output').hidden=false;timer=setTimeout(()=>$('output').hidden=true,5000)}
function popup(title,body){modal.scrollTop=0;modal.innerHTML='<div class="row"><h2>'+esc(title)+'</h2>'+btn('close','關閉')+'</div>'+body+'<p id="err" class="error"></p>';if(!modal.open)modal.showModal()}
async function api(op,args={}){let resp=await fetch('/api',{method:'POST',headers:{Authorization:'Bearer '+token,'Content-Type':'application/json'},body:JSON.stringify({op,...args})});const r=await resp.json();if(!resp.ok)throw Error(r.error||'操作失敗');return r}
$('#signin').onsubmit=async ev=>{ev.preventDefault();token=$('form input').value;try{await render()}catch(err){token='';notify(err.message)}};
$('#exit').onclick=()=>location.reload();
const chosen=()=>all('.seat:checked').map(a=>a.value);
function jobs(){return data.jobs.slice(0,8).map(j=>'<button class="job" data-cmd="job:'+esc(j.id)+'"><span class="row"><small>'+esc(j.num)+(j.environment?.mode==='demo'?'　示範':'')+'</small>'+tag(j.status,j.state!=='done')+'</span><span class="cut">'+esc(j.topic.split('\n')[0])+'</span></button>').join('')||'<div class="empty"><img src="/synedria.svg" alt="Nyx"><small>NYX　/　議會夜梟</small>尚無任務。確認第一場會議後，這裡會顯示進度。</div>'}
function dashboard(){return '<div class="banner"><div><small>執行環境'+(data.discord_enabled?' · Discord Council 已啟用':'')+'</small><div class="number">'+(data.environment.mode==='demo'?'示範模式 · 不呼叫模型':data.live?'正式模式 · 確認後可能計費':'預演 · 不呼叫模型')+'</div></div>'+[['可選成員',data.agents.filter(a=>a.line&&a.enabled).length],['歷史會議',data.meetings.length],['排隊或執行',data.jobs.filter(j=>['queued','calling'].includes(j.state)).length]].map(([l,n])=>'<div><small>'+l+'</small><div class="number"><strong>'+n+'</strong></div></div>').join('')+'</div><div id="reviewQueue">'+integrity5(false)+health5(true)+inbox(data.reviews)+'</div><div class="split"><section><h2>新增會議</h2><div class="presets">'+data.templates.map((t,i)=>btn('template:'+i,t.name)).join('')+'</div><label>議題</label><textarea id="topic" placeholder="輸入問題、已知條件與希望取得的結果"></textarea><small>最多 8,000 字。請先移除敏感資料。</small><p id="parentInfo"></p>'+researchPanel()+picker6('method6')+'<label>模型輸出語言</label><select id="language"><option value="auto">依原題自動判斷</option><option value="zh-TW">繁體中文</option><option value="en">English</option></select><label>核准記憶額度</label><select id="budget"><option value="standard">標準 · 5 筆 / 1,200 字</option><option value="none">不帶記憶</option><option value="expanded">擴充 · 12 筆 / 7,200 字（可能增加費用）</option></select><label>討論方式</label><select id="mode">'+['快議','圓桌','盲評','辯論','分工','單席'].map(x=>'<option>'+x+'</option>').join('')+'</select><p id="modehint"></p><label>參與成員 · 按勾選順序排席</label><div id="seats">'+data.agents.filter(a=>a.enabled&&a.line).map(a=>'<label class="chip"><input type="checkbox" class="seat" value="'+esc(a.name)+'" '+((data.preferences.seats||['Claude','Codex','Gemini','Grok']).includes(a.name)?'checked':'')+'>'+esc(a.name)+'</label>').join('')+'</div><p id="order"></p><div class="actions">'+btn('route4','建議流程')+btn('auto','推薦快議成員')+btn('preview','預覽會議','primary')+'</div><p id="why"></p></section><section><div class="row"><h2>議會動態</h2>'+btn('refresh','更新')+'</div><div id="jobs">'+jobs()+'</div></section></div>'}
let order=[];
function showorder(){let m=$('#mode').value;$('#modehint').textContent=({單席:'只呼叫一位成員',快議:'各自提案，首席總結',圓桌:'具名交叉評論，首席總結',盲評:'至少三個不同後端，排除自評',辯論:'四席依序為正方、反方、查核、裁決',分工:'首席拆解及整合，末席驗收'})[m];$('#order').textContent=order.join(' → ')}
function agents(){return health5()+'<div class="row"><p>管理角色、行為與開會權限。</p>'+btn('muse','設定 Muse')+btn('new','新增成員','primary')+'</div><div class="grid">'+data.agents.map((a,i)=>'<article><div class="row"><span class="avatar">'+esc(a.name.slice(0,2).toUpperCase())+'</span>'+tag(a.enabled?(a.line?'可開會':'僅 CLI'):'停用',!a.enabled)+'</div><h2>'+esc(a.name)+'</h2><b>'+esc(a.role)+'</b><p>'+esc(a.personality)+'</p><div class="sub"><small>'+esc(a.adapter+' '+a.model)+'</small><div class="actions">'+btn('edit:'+i,'編輯')+btn('clone:'+i,'建立分身')+'</div></div></article>').join('')+'</div>'}
function history(){return '<section><input id="search" placeholder="用議題或會議 ID 搜尋">'+data.meetings.map(a=>'<button class="job" data-cmd="read:'+esc(a.id)+'"><small>'+esc(a.ts)+' UTC　'+a.count+' 則　'+esc(a.id)+'</small><span class="cut">'+esc(a.title)+'</span></button>').join('')+'</section>'}
function memories(){return '<section class="lookup"><h2>知識檢索</h2><div><input id="query" placeholder="搜尋核准記憶與文件段落">'+btn('lookup','搜尋')+'</div><div id="hits"></div></section><div class="row"><p>核准前請核對來源及目前生效的版本。</p>'+btn('add','新增候選','primary')+'</div><div class="grid">'+data.memories.map((a,i)=>'<article><div class="row"><b>M'+a.id+'</b>'+tag(({approved:'核准',candidate:'候選',revoked:'已撤銷',rejected:'已拒絕'})[a.status],a.status!='approved')+'</div><small>'+esc(a.key)+'</small><pre>'+esc(a.body)+'</pre><p>'+esc(a.origin)+' · 來源 '+(a.ref??'本人')+' · 版本 '+a.version+(a.until?' · 到期 '+esc(a.until):'')+'</p><div class="actions">'+(a.status==='candidate'?(a.key.startsWith('draft.')?'請先在 CLI 正式命名':(a.version===a.expected?btn('approve:'+i,'核准'):btn('rebase:'+i,'重新綁定')))+btn('reject:'+i,'拒絕'):a.status==='approved'?btn('revoke:'+i,'撤銷'):'')+'</div></article>').join('')+'</div>'}
function backups(){return integrity5(true)+'<section><h2>本機還原點</h2><p>服務每兩分鐘檢查一次，距上次快照滿一小時且佇列空閒時備份。保留最近 48 份自動備份，手動備份另存。請另外保存一份離機副本。</p>'+btn('backup','立即備份','primary')+data.backups.map(b=>'<div class="sub">'+esc(new Date(b.ts*1000).toLocaleString())+'<br><code>'+esc(b.name)+'</code><p>'+tag(b.rehearsed?'建立時還原演練通過':'舊快照 · 未記錄演練',!b.rehearsed)+' '+btn('drill7:'+b.name,'驗證還原')+'</p></div>').join('')+'</section>'}
async function render(){data=await api('state');if(data.role)tab=7;document.body.classList.add('signed');$('#exit').hidden=false;$('nav').innerHTML=pages.map((p,i)=>data.role?'':btn('tab:'+i,p,i===tab?'on':'').replace('>'+p,'>'+icon(i)+p)).join('');window.scrollTo(0,0);if(tab===7)return observatory();if(tab===8){el.innerHTML='<div id="fleet"><p>讀取議會狀態…</p></div>';return refreshFleet()}el.innerHTML='<small>'+esc(data.preferences.assistant||'Synedria')+'　 /　 '+esc(data.project)+'　 /　 <span data-ui>私人工作區</span></small><h1>'+pages[tab]+'</h1>'+[dashboard,agents,history,memories,backups,ledger,caseIndex][tab]();if(!tab){providers().catch(e=>notify(e.message));order=chosen();if(data.preferences.seats){order=data.preferences.seats.filter(x=>order.includes(x));$('#mode').value=data.preferences.discussion||'快議'}showorder();$('#mode').onchange=showorder;all('.seat').forEach(a=>a.onchange=()=>{order=order.filter(x=>x!==a.value);if(a.checked)order.push(a.value);showorder()})}if(tab===6&&data.schema===6)await loadCases();if(tab===2)$('#search').oninput=()=>all('.job').forEach(n=>n.hidden=!n.textContent.toLowerCase().includes($('#search').value.toLowerCase()))}
let editing=null,source=null;
async function command(text,options={}){const r=await api('command',{text,...options});if(!r)return;const opts=r.quickReply?.items||[];popup('會議確認', (r.text.match(/^已受理 ([0-9a-f]{16})/)?btn('watch:'+r.text.split(' ')[1].slice(0,16),'進入即時議會','primary'):'')+'<pre>'+esc(r.text)+'</pre><div class="actions">'+opts.map(o=>btn('cmd:'+o.action.data.slice(4),o.action.label)).join('')+'</div>')}
async function action(op,id){
 if(op==='drill7'){
  const result=await api('drill7',{name:id});
  return popup('還原演練',tag(result.status)+'<p>'+esc(id)+' · Schema '+result.schema+' · '+result.meetings+' 場</p><p>空白暫存工作區還原成功。已核對資料庫摘要與成員設定，現行工作區保持原狀。</p>');
 }
 if(op==='lab')return lab6(id);
 if(op==='library6')return library6();
 if(op==='rerun6')return command('',{replay:id,strategy_id:$('#replayStrategy').value});
 if(op==='model6')return command('',{replay:id,reflect:$('#critic').value});
 if(op==='review6'){
  const [action,sid,value]=id.split(':');
  if(action!=='candidate'&&!confirm('確認變更策略狀態？此操作將記入歷程。'))return;
  await api('strategy6',{action,id:sid,rule:value,key:value});
  await render();return library6();
 }
 if(op==='report5')return report5(id);
 if(op==='acceptRestore'){
  if(!confirm('已向最新可信紀錄核對還原時間及有效決策，恢復自動記憶注入？'))return;
  await api('accept_restore',{confirmed:true,notice:data.safety.notice});return render()
 }
 if(op==='investigate')return investigate();
 if(op==='clearSources'){$('#results').textContent='';$('#keywords').value='';$('#consent').checked=false;return}
 if(op.startsWith('ops'))return fleetAction(op,id);
 if(op.endsWith('4'))return act4(op,id);
 if(op==='syncReviews')return refreshReviews();
 if(op.startsWith('case'))return caseAction(op,id);
 if(op==='muse')return popup('Meta Muse · 選用席位','<p>在本機終端機依序執行。金鑰只在終端機輸入，請勿貼入議題。測試需確認，可能計費。</p><pre>synedria muse add\nsynedria muse key\nsynedria muse check\nsynedria muse test\nsynedria agent enable Muse</pre><p>已有 Muse 時略過第一行。重新整理後選取成員。僅限本機模式禁止外送。</p>');
 if(op==='watch')return watch(id);
 if(op==='decide')return decide(id);
 if(op==='saveDecision'){
   const payload=Object.fromEntries(labels.map((l,i)=>[l,$('#dec'+i).value]));
   await api('decision',{...payload,id,version:decisionRev});
   modal.close();tab=5;await render();return notify('已送審，核准後才能帶入會議')
 }
 if(op==='follow'){
   modal.close();tab=0;await render();
   $('#topic').dataset.parent=id;
   $('#topic').value='請檢驗前場結論並指出反例。';
   $('#parentInfo').textContent='另議 '+id+' · 預覽會附上完整原題與前場摘要，請確認新成員可接收。';
   $('#parentInfo').appendChild(document.createElement('button')).textContent='解除關聯';
   $('#parentInfo button').onclick=()=>{delete $('#topic').dataset.parent;$('#parentInfo').textContent=''};
   $('#topic').focus();return notify('請檢閱節錄，可改選成員後另開新場')
 }
 if(op==='close'){modal.close();if(tab===8)await refreshFleet();return}
 if(op==='tab'){tab=+id;return render()}
 if(op==='refresh'){data=await api('state');if(!$('#jobs'))return;$('#jobs').innerHTML=jobs();$('.banner').outerHTML=dashboard().split('<div id="reviewQueue">')[0];return}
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
 if(op==='preview'){if(!$('#topic').value.trim()||($('#mode').value==='單席'?order.length!==1:order.length<2))throw Error('請填議題並核對席位數');return command($('#mode').value+' @'+order.join(',')+' '+$('#topic').value.trim(),{strategy_id:$('#method6').value,parent:$('#topic').dataset.parent,language:$('#language').value,research_ids:all('.refpick:checked').map(x=>x.value),memory_budget:$('#budget').value})}
 if(op==='cmd'){await command(id);await render();return}
 if(op==='job'){let j=data.jobs.find(x=>x.id===id);if(['unknown','blocked','cancelled'].includes(j.state))return inspectJob(id);if(['queued','calling'].includes(j.state))return watch(id);const audit=j.state==='done'?await api('audit',{id}):null;return popup(j.num+' · '+j.status,'<p>'+esc(j.environment?.mode==='demo'?'模擬結果 · 未呼叫模型':'')+'</p><pre>'+esc(j.topic)+'</pre><small>'+esc(id)+'</small><p>結構檢查，無外部事實查核</p>'+Object.entries(j.checks).map(([key,v])=>'<p>'+(v?'✓ ':'待查 ')+esc(key)+'</p>').join('')+(audit?.metrics?.length?'<table><tr><th>成員</th><th>耗時</th><th>字元</th><th>嘗試</th></tr>'+audit.metrics.map(m=>'<tr><td>'+esc(m.who)+'</td><td>'+(m.elapsed_ms/1000).toFixed(2)+' s</td><td>'+esc(m.chars)+'</td><td>'+esc(m.attempts)+'</td></tr>').join('')+'</table>':'')+(audit?.evidence||[]).map(x=>'<p>'+esc('M'+x.id+' · '+(x.matched?'原文吻合':'引文待查')+' · '+x.quote)+'</p>').join('')+(j.state==='done'?btn('report5:'+id,'決策報告','primary')+btn('lab:'+id,'反思與重演')+btn('opsRisk:'+id,'席位與時間軸')+btn('read:'+id,'開啟發言')+btn('watch:'+id,'議會回放')+btn('decide:'+id,'記錄決策','primary')+btn('cmd:延續 '+id,'延續')+btn('cmd:轉辯論 '+id,'轉辯論'):''))}
 if(op==='read'){let rows=await api('read',{id});const refs=await api('sources',{id});popup('會議 '+id,(data.jobs.some(j=>j.id===id&&j.state==='done')?btn('report5:'+id,'決策報告','primary')+btn('lab:'+id,'反思與重演'):'')+(refs.length?'<details class="research"><summary>研究來源 · '+refs.length+' 筆 · 僅摘錄</summary>'+researchCards(refs,false)+'</details>':'')+rows.map((r,i)=>'<details '+(i===rows.length-1?'open':'')+'><summary>'+esc(r.who)+' · '+esc(r.time)+' UTC</summary><div class="doc">'+markdown(r.text)+'</div>'+(r.who!=='User'&&r.published?btn('extract:'+i,'摘錄為候選'):'')+'</details>').join(''));source=rows;return}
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
 const d=['M3 3h7v7H3z M14 3h7v7h-7z M3 14h7v7H3z M14 14h7v7h-7z','M3 20v-2a5 5 0 0 1 5-5h2a5 5 0 0 1 5 5v2 M13 7a4 4 0 1 1-8 0a4 4 0 1 1 8 0 M16 4q6 3 0 6 M17 13q5 1 4 7','M3 4v6h6 M3 10a9 9 0 1 1 1 7 M12 7v6l4 2','M5 3h14v18l-7-5-7 5z','M3 6a9 3 0 1 0 18 0a9 3 0 1 0-18 0 M3 6v12a9 3 0 0 0 18 0V6 M3 12a9 3 0 0 0 18 0','M4 3h16v18H4z M7 8h10 M7 13l3 3 6-6','M3 5h7l2 3h9v12H3z M7 12h10 M7 16h7','M2 12h5l3-8 4 16 3-8h5','M3 4h18v16H3z M3 10h18 M10 10v10'][i];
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
 return btn('library6','策略記憶')+'<div class="banner"><div><small>DECISION MEMORY</small><h2>保留決策，也保留當時的理由。</h2>在已完成的議會選擇「記錄決策」。核准後可供後續會議引用。</div></div>'+
 '<input id="findDecision" placeholder="搜尋決策、理由、異議或會議 ID">'+
 (list.map(m=>{
 const d=unpack(m.body),sid=m.key.slice(9),i=data.memories.indexOf(m),active=m.status==='approved',draft=m.status==='candidate';
 return '<article class="decision"><div class="row"><small>M'+m.id+'　'+esc(sid)+(m.base?'　承接 M'+m.base:'')+'</small>'+tag(({approved:'已核准',candidate:'待審',rejected:'已拒絕',revoked:'已撤銷'})[m.status],!active)+'</div><h2>'+esc(d.決策||m.body)+'</h2>'+
 labels.slice(1).filter(l=>d[l]).map(l=>'<div class="fact"><b>'+l+'</b><span>'+esc(d[l])+'</span></div>').join('')+
 (active&&d.複查日&&d.複查日<=today?tag('已到複查日',true):'')+
 '<p>'+esc(m.reviewer||'本人建議')+'　'+esc(m.at||'')+'</p><div class="actions">'+btn('report5:'+sid,'報告與回訪')+decisionDiff(m)+btn('read:'+sid,'查閱原會議')+(draft?(m.version===m.expected?btn('approve:'+i,'核准','primary'):btn('rebase:'+i,'重新綁定'))+btn('reject:'+i,'拒絕'):active?btn('decide:'+sid,'更新結果或修訂')+btn('revoke:'+i,'撤銷'):'')+'</div></article>'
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
    $('#stage').innerHTML='<div class="row">'+tag((r.environment.mode==='demo'?'示範　':'')+r.status)+(paused&&r.state==='calling'?tag('本批完成後暫停',true):'')+'<b>'+r.turns.length+' / '+r.total+'</b></div><progress value="'+r.turns.length+'" max="'+r.total+'"></progress><small>依計畫順序刊登　'+(r.blind?'盲評期間關閉補充':'')+'</small>';
    $('#partial').hidden=!r.partial;
    $('#partial').textContent='串流草稿 · 尚未完成\n'+r.partial;
    const key=[can,paused,r.state,r.blind].join('/');
    if(key!==previous){
     const keep=$('#extra')?.value||'';
     $('#controls').innerHTML=can?'<button id="toggle">'+(paused?'繼續議會':'下一批前暫停')+'</button>'+(r.blind?'':'<input id="extra" maxlength="1200" placeholder="補充資料或指定後續成員回應"><button id="sendNote">確認補充</button>'):r.state==='done'?btn('decide:'+id,'記錄決策','primary')+btn('follow:'+id,'邀請其他成員另議')+btn('read:'+id,'完整發言'):'';
     if(['unknown','blocked','queued'].includes(r.state))$('#controls').insertAdjacentHTML('beforeend',btn('opsRisk:'+id,'核對與結案'));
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

const caseLabels={ack:'已檢視',case:'建立案件',evidence:'證據',hypothesis:'假設',decision:'鎖定決策',outcome:'結果',reuse:'舊案回饋',meeting:'議會',prediction:'預測',assumption:'前提',refutation:'推翻條件',dissent:'異議'};
const caseApi=(kind,fields={})=>api('case',{kind,...fields});
const caseBox=(id,title)=>'<label for="'+id+'">'+title+'</label><textarea id="'+id+'" maxlength="8000"></textarea>';
function caseIndex(){
 if(data.schema!==6)return '<section><h2>啟用案件簿</h2><p>先排空任務，停止服務並備份。執行以下指令後重新啟動。</p><pre>./synedria upgrade-cases</pre></section>';
 return '<div class="split"><section><h2>建立案件</h2><p>貼上已去識別的現象或紀錄。第一行用作標題，儲存後只能追加更正。</p>'+attachment()+caseBox('caseText','第一份證據')+btn('caseNew','儲存到本機','primary')+'</section><section><h2>案件簿</h2><div class="actions"><input id="caseQuery" maxlength="160" placeholder="搜尋舊案、證據、決策鍵及經驗">'+btn('caseFind','搜尋')+btn('caseDue','待複審')+'</div><small>僅供本人比對，搜尋結果不會傳給模型。</small><div id="caseList"></div></section></div>';
}
async function loadCases(mode=''){
 const rows=(await caseApi('list',{query:mode==='caseFind'?$('#caseQuery').value:''})).filter(r=>mode!=='caseDue'||r.flags.length);
 if($('#caseList'))$('#caseList').innerHTML=rows.map(r=>'<button class="job" data-cmd="caseOpen:'+esc(r.id)+'"><small>'+esc(r.id)+' · '+r.rev+' 筆</small><span class="cut">'+esc(r.title)+'</span>'+r.flags.map(f=>'<small>'+tag('複審',true)+' '+esc(f)+'</small>').join('')+'</button>').join('')||'查無案件';
}
let currentCase;
function attachment(id="caseFile"){
 return '<label>選用文字附件（UTF-8，最多 8,000 字）</label><input id="'+id+'" type="file" accept=".txt,.log,.sql,.plan,.csv,.md,.json"><small>匯入後請先檢閱。只保存檔名與整理後的文字，雜湊以儲存內容為準。</small>';
}
document.addEventListener('change',async ev=>{
 if(!['caseFile','moreFile'].includes(ev.target.id))return;
 const file=ev.target.files[0],box=modal.open?$('#text'):$('#caseText');
 if(!file||!box)return;
 try{
   if(file.size>32000)throw Error('請先擷取需要的段落');
   const body=new TextDecoder('utf-8',{fatal:true}).decode(await file.arrayBuffer());
   if(!body.trim()||body.includes('\0')||Array.from(body).length>8000)throw Error('請提供 1 到 8,000 字的純文字檔');
   if(box.value.trim()&&!confirm('以附件文字取代目前輸入？')){ev.target.value='';return}
   box.value=body
 }catch(e){ev.target.value='';notify(e.message)}
});
async function openCase(id){
 const rows=await caseApi('read',{id});
 if(!rows.length)throw Error('找不到案件');
 currentCase={id,rev:rows.at(-1).rev,rows};
 const state=await caseApi('review',{id,rev:currentCase.rev});
 const reviewPanel=state.decision?'<section><h3>決策 #'+state.decision+' · '+esc(state.due||'未排定複審')+'</h3>'+state.flags.map(f=>'<p>'+tag('待確認',true)+' '+esc(f)+'</p>').join('')+(state.flags.length&&JSON.stringify(rows.at(-1).flags)!==JSON.stringify(state.flags)?btn('caseAck','標記已檢視，保留警示'):'')+state.progress.map(i=>'<p>'+tag(i.verdict)+' '+esc(i.id+' '+caseLabels[i.kind]+' · '+i.text)+(i.evidence?'　依據 #'+i.evidence:'')+'</p>').join('')+'</section>':'';
 const select='<details><summary>組合證據 · 最多 8 份</summary>'+rows.filter(r=>r.kind==='evidence').map(r=>'<label><input type="checkbox" class="packetRef" value="'+r.rev+'"> #'+r.rev+' '+esc(r.filename||r.text.slice(0,55))+'</label>').join('')+btn('casePacket','預覽行號與內容','primary')+'</details>';
 const timeline=rows.slice(1).reverse().map(r=>'<div class="sub"><small>#'+r.rev+'　'+caseLabels[r.kind]+'　'+esc(r.time)+'</small>'+
 (r.filename?'<p>'+esc(r.filename)+'</p>':'')+
 (r.sha256?'<details><summary>內容 SHA-256</summary><code>'+esc(r.sha256)+'</code></details>':'')+
 (r.cutoff?'<p>重演至 '+esc(r.cutoff)+' · #'+esc(r.evidence.join(', #'))+'</p>':'')+
 (r.key?'<p>決策鍵 '+esc(r.key)+'</p>':'')+(r.retired?.length?'<p>本版移除 '+esc(r.retired.join(', '))+'</p>':'')+
 (r.known?'<p>發生 '+esc(r.occurred||'未知')+'　得知 '+esc(r.known)+'</p>':'')+
 (r.supersedes?'<p>取代決策 #'+r.supersedes+'</p>':'')+
 (r.verdict?'<p>'+esc(r.target||'全案')+' · '+esc(r.verdict)+' · 依據 #'+r.evidence+'</p>':'')+
 '<pre>'+esc(r.text)+'</pre>'+(r.test?'<p>驗證方式　'+esc(r.test)+'</p>':'')+(r.lesson?'<p>經驗　'+esc(r.lesson)+'</p>':'')+
 (r.items||[]).map(i=>'<p>'+esc(i.id)+' · '+caseLabels[i.kind]+'　'+esc(i.text)+'</p>').join('')+
 (r.kind==='meeting'?btn('read:'+r.text,'查看發言')+btn('caseSources:'+r.text,'核對引文'):r.kind==='evidence'?btn('caseMeet:'+r.rev,'用這份證據盲評'):'')+'</div>').join('');
 popup(rows[0].title,'<small>'+esc(id)+' · 查閱回饋 '+rows.filter(r=>r.kind==='reuse').length+' 次</small><div class="actions">'+btn('caseSimilar','找相似案件')+btn('caseBatch','匯入多份附件')+btn('caseReplay','依時間重演','primary')+['evidence','hypothesis','decision','outcome','reuse'].map(k=>btn('caseForm:'+k,caseLabels[k])).join('')+'</div>'+reviewPanel+select+timeline);
}
async function caseAction(op,id){
 if(op==='caseFind'||op==='caseDue')return loadCases(op);
 if(op==='caseNew'){
   const r=await caseApi('new',{text:$('#caseText').value,filename:$('#caseFile').files[0]?.name});
   $('#caseText').value='';$('#caseFile').value='';await loadCases();return openCase(r.id)
 }
 if(op==='caseAck'){
   await caseApi('ack',{id:currentCase.id,rev:currentCase.rev});
   await refreshReviews();return openCase(currentCase.id)
 }
 if(op==='caseSimilar'){
  const key=currentCase.rows[0].title.slice(0,150);
  const items=(await caseApi('list',{query:key})).filter(x=>x.id!==currentCase.id).slice(0,5);
  return popup('相似案件 · 僅供人工比對','<p>依標題與內文關鍵字排序，不會自動提供給模型。</p>'+(items.map(x=>btn('caseOpen:'+x.id,x.title)).join('')||'沒有相似紀錄')+btn('caseOpen:'+currentCase.id,'返回原案'))
 }
 if(op==='caseOpen')return openCase(id);
 const {id:cid,rev,rows}=currentCase;
 if(op==='caseBatch')return popup('批次匯入證據','<p>選 1–8 份 UTF-8 記錄，合計最多 16,000 字。先核對檔名與機密資料。得知時間採存入時間。</p><input id="batchFiles" type="file" multiple accept=".txt,.log,.sql,.plan,.md,.csv,.json">'+btn('caseInspect','檢閱檔案')+btn('caseOpen:'+cid,'返回'))
 if(op==='caseInspect'){
   const files=Array.from($('#batchFiles').files)
   if(!files.length||files.length>8||files.some(f=>f.size>32000))throw Error('最多 8 份，每份不超過 32,000 bytes')
   const batch=await Promise.all(files.map(async f=>({filename:f.name,text:new TextDecoder('utf-8',{fatal:true}).decode(await f.arrayBuffer())})))
   if(currentCase.id!==cid||!modal.open)return
   currentCase.batch=batch
   return popup('確認證據 · 寫入後不能刪改',batch.map((f,i)=>'<label>'+esc(f.filename)+'</label><textarea class="batchText" maxlength="8000">'+esc(f.text)+'</textarea>').join('')+btn('caseImport','確認追加','primary')+btn('caseOpen:'+cid,'返回'))
 }
 if(op==='caseImport'){
   const files=all('.batchText').map((t,i)=>({filename:currentCase.batch[i].filename,text:t.value}))
   if(Array.from(files.map(f=>f.text).join('')).length>16000)throw Error('合計超過 16,000 字')
   await caseApi('batch',{id:cid,rev,files})
   await loadCases();await refreshReviews();return openCase(cid)
 }
 if(op==='caseSources'){
   const hits=await caseApi('sources',{id:cid,rev,sid:id});
   return popup('行號核對',btn('caseOpen:'+cid,'返回案件')+'<p>僅檢查出處是否存在，最多 200 條，每行顯示前 500 字。請自行核對推論。</p>'+(hits.map(h=>'<div class="sub">'+tag(h.ref,h.source===null)+' '+esc(h.who)+'<p>'+esc(h.context)+'</p><pre>'+esc(h.source??'找不到本次證據行')+'</pre></div>').join('')||'沒有可辨識的行號引用'))
 }
 if(op==='casePacket'){
   currentCase.snap=await caseApi('packet',{id:cid,rev,refs:all('.packetRef:checked').map(x=>+x.value)});
   return caseAction('caseMeet','packet')
 }
 if(op==='caseReplay'){
   return popup('依時間重演',field('cutoff','截止時間（含時區）',rows[1].time)+'<p>只讀取當時已收錄且已得知的證據。排除決策、歷史記憶與回填結果。預覽不會呼叫模型。</p>'+btn('caseCheck','檢視證據','primary')+btn('caseOpen:'+cid,'返回'))
 }
 if(op==='caseCheck'){
   currentCase.snap=await caseApi('replay',{id:cid,rev,cutoff:$('#cutoff').value});
   return caseAction('caseMeet','replay')
 }
 if(op==='caseMeet'){
   const choices=data.agents.filter(a=>a.enabled&&a.line&&(data.environment.mode==='demo'||(a.adapter==='chat'&&/^https?:\/\/127\.0\.0\.1[:/]/.test(a.endpoint))));
   return popup('案件盲評',(['packet','replay'].includes(id)?'<pre>'+esc(currentCase.snap.text)+'</pre>':'')+'<p>選三到五個不同後端。首輪不提供歷史記憶與角色，交叉評論才輪派角度。正式執行限地端模式。</p>'+choices.map(a=>'<label><input type="checkbox" class="caseSeat" value="'+esc(a.name)+'"> '+esc(a.name)+'</label>').join('')+(id==='replay'?'': '<label><input type="checkbox" id="caseMemo"> 互評開始時帶入相關核准記憶</label>')+btn('casePreview:'+id,'預覽資料與呼叫次數','primary'))
 }
 if(op==='casePreview'){
   const seats=all('.caseSeat:checked').map(a=>a.value);
   if(seats.length<3||seats.length>5)throw Error('請選三到五席');
   if(id==='packet')return command('盲評 @'+seats.join(',')+' '+currentCase.snap.text,{incident:{id:cid,rev,refs:currentCase.snap.refs},memory_budget:$('#caseMemo').checked?'standard':'none'});
   if(id==='replay')return command('盲評 @'+seats.join(',')+' '+currentCase.snap.text,{incident:{id:cid,rev,cutoff:currentCase.snap.cutoff},memory_budget:'none'});
   return command('盲評 @'+seats.join(',')+' '+rows.find(r=>r.rev===+id).text,{incident:{id:cid,rev,evidence:+id},memory_budget:$('#caseMemo').checked?'standard':'none'})
 }
 if(op==='caseForm'){
   let body=id==='reuse'?'':caseBox('text','內容');
   if(id==='evidence')body+=attachment('moreFile')+field('occurred','發生時間（選填，含時區）')+field('known','得知時間（預設現在，如 2026-12-22T14:00+08:00）');
   if(id==='hypothesis')body+=caseBox('test','可以推翻它的測試');
   if(id==='decision')body+=field('key','決策鍵（選填，同鍵異文會提醒）')+field('due','複審時間（選填，含時區）')+'<p>未變條目沿用編號，改寫會產生新編號。每行一項。</p>'+['assumption','prediction','dissent','refutation'].map(k=>caseBox(k,caseLabels[k])).join('')+'<label><input id="confirmCase" type="checkbox"> 確認鎖定，舊版仍保留。本動作不核准共享記憶。</label>';
   if(id==='outcome')body+='<label>回填對象</label><select id="target"><option value="">全案</option>'+rows.flatMap(r=>r.kind==='hypothesis'?[{id:'H'+r.rev,text:r.text}]:(r.items||[])).filter((i,n,a)=>a.findIndex(j=>j.id===i.id)===n).map(i=>'<option value="'+esc(i.id)+'">'+esc(i.id+' '+i.text.slice(0,48))+'</option>').join('')+'</select><label>判定</label><select id="verdict"><option>無法判定</option><option>成立</option><option>排除</option></select><label>依據</label><select id="evidence">'+rows.filter(r=>r.kind==='evidence').reverse().map(r=>'<option value="'+r.rev+'">#'+r.rev+' '+esc(r.text.slice(0,48))+'</option>').join('')+'</select>'+caseBox('lesson','經驗（選填）');
   if(id==='reuse')body+='<label>翻出這個案例後，有改變做法嗎？</label><select id="answer"><option>不確定</option><option>有</option><option>沒有</option></select>';
   popup(caseLabels[id],body+btn('caseSave:'+id,'追加紀錄','primary')+btn('caseOpen:'+cid,'返回'));
   if(id==='decision'){
     const old=rows.slice().reverse().find(r=>r.kind==='decision');
     if(old){$('#key').value=old.key||'';$('#text').value=old.text;for(const i of old.items)$('#'+i.kind).value+=i.text+'\n'}
   }
   return
 }
 if(op==='caseSave'){
   const fields=Object.fromEntries(all('dialog textarea, dialog select, dialog input:not([type=checkbox]):not([type=file])').map(n=>[n.id,n.value]));
   if(id==='decision'&&fields.key.trim()){
     const conflicts=await caseApi('conflicts',{id:cid,key:fields.key,text:fields.text});
     if(conflicts.length&&!confirm('同鍵異文，請確認是否仍鎖定？\n'+conflicts.map(r=>r.id+' '+r.text).join('\n')))return
   }
   if(id==='evidence')fields.filename=$('#moreFile').files[0]?.name;
   if(fields.evidence)fields.evidence=Number(fields.evidence);
   await caseApi(id,{...fields,id:cid,rev,confirm:!!$('#confirmCase')?.checked});
   await loadCases();await refreshReviews();return openCase(cid)
 }
}

function inbox(rows=[]){
 if(data.schema!==6)return '';
 const active=rows.filter(r=>!r.acknowledged&&r.state!=='tracked');
 const title={attention:'需要複審',upcoming:'七天內到期',open:'等待驗證'};
 const entries=active.map(r=>'<button class="job" data-cmd="caseOpen:'+esc(r.id)+'">'+tag(title[r.state],r.state==='attention')+' '+esc(r.id)+' · 決策 #'+r.decision+' · '+r.pending+' 項未定'+(r.due?' · '+esc(new Date(r.due).toLocaleString()):'')+'</button>');
 return '<section aria-live="polite"><div class="row"><h2>決策追蹤 · '+active.length+'</h2>'+btn('syncReviews','重新檢查')+'</div>'+entries.slice(0,3).join('')+(entries.length>3?'<details><summary>其他 '+(entries.length-3)+' 筆</summary>'+entries.slice(3).join('')+'</details>':'')+(!entries.length?'<p>目前沒有待處理提醒。</p>':'')+'</section>';
}
async function refreshReviews(){
 const box=$('#reviewQueue');
 if(!box||data.schema!==6)return;
 const rows=await api('reviews');
 if(box.isConnected){data.reviews=rows;box.innerHTML=integrity5(false)+health5(true)+inbox(rows)}
}
setInterval(()=>{if(!document.hidden)refreshReviews().catch(()=>notify('複審清單未更新，請檢查連線'))},60000);

let audit4,selected4,scope4='all';
function live4(r){
 const j=r.jobs.find(x=>x.id===selected4)||r.jobs[0];
 const ms=n=>n==null?'—':(n/1000).toFixed(2)+' s';
 const agents=Object.entries(r.totals).map(([name,m])=>'<tr><td>'+esc(name)+'</td><td>'+m.attempts+'</td><td>'+ms(m.ms.length?m.ms.reduce((a,b)=>a+b,0)/m.ms.length:null)+'</td><td>'+(m.tokens||'—')+'</td><td>'+(m.priced?'$'+m.usd.toFixed(5):'—')+'</td></tr>').join('');
 const stats=Object.entries(r.stats).map(([key,val])=>'<tr><td>'+esc(({assumption:'前提',prediction:'預測',dissent:'異議',hypothesis:'假設',refutation:'推翻條件'})[key]||key)+'</td>'+Object.values(val).map(n=>'<td>'+n+'</td>').join('')+'</tr>').join('');
 const grid=(headers,rows)=>rows?'<div class="scroll4"><table><thead><tr>'+headers.split(' ').map(h=>'<th>'+h+'</th>').join('')+'</tr></thead><tbody>'+rows+'</tbody></table></div>':'<p>尚無紀錄</p>';
 const path=j?.steps.map((s,i)=>'<div class="node4 '+(s.state==='calling'?'hot':'')+'"><small>'+String(i+1).padStart(2,'0')+' / '+esc(s.state)+'</small><b>'+esc(s.name)+'</b>'+esc(s.label)+'<small>'+ms(s.elapsed_ms)+'</small></div>').join('');
 const details=j?.steps.filter(s=>s.context).map(s=>'<tr><td>'+esc(s.name)+' · '+esc(s.label)+'</td><td>'+esc(s.context.memory.join(', ')||'無')+'</td><td>'+esc([s.context.evidence].flat().join(', ')||'無')+'</td><td>'+s.context.messages+'</td><td>'+s.attempts+'</td><td>'+esc(s.error||'—')+'</td></tr>').join('');
 const parent=j?.steps[0]?.context?.parent;
 return '<div class="banner"><div><small>最近 80 場內 · '+({all:'含示範',demo:'示範',live:'真實'})[scope4]+'</small><h2>'+r.n+' 筆耗時</h2></div>'+[50,95,99].map((n,i)=>'<div><small>P'+n+'</small><h2>'+ms(r.pct[i])+'</h2></div>').join('')+'</div>'+
 (j?'<section><h2>執行路徑</h2><div class="flow4">'+r.jobs.map(a=>btn('trace4:'+a.id,a.id.slice(0,8)+' · '+a.state,a===j?'primary':'')).join('')+'</div><p>'+esc(j.id)+'　'+esc(j.mode)+(parent?' · 前場僅節錄 '+esc(parent):'')+'</p><div class="flow4">'+(path||'等待執行紀錄')+'</div>'+grid('席位 記憶 證據編號 訊息數 嘗試 錯誤',details)+'</section>':'')+
 '<div class="split"><section><h2>模型用量</h2>'+grid('席位 嘗試 平均耗時 Tokens 估算USD',agents)+'<p>僅計有回報的用量，依目前單價估算。缺值顯示 —。</p></section><section><h2>決策回填</h2>'+grid('類型 成立 排除 無法判定 待驗證',stats)+'<p>按最新版本逐項計數，包含未回填項目。</p></section></div>';
}
async function observatory(){
 const r=await api('observe',{scope:scope4});
 if(tab!==7)return;
 audit4=r;
 const owner=r.role==='owner';
 el.innerHTML='<small>NYX　/　OBSERVATORY　·　'+esc(r.user)+'　/　'+esc(r.role)+'</small><div class="row"><h1>監控中心</h1>'+'<div class="actions">'+btn('filter4:all','全部')+btn('filter4:live','真實')+btn('filter4:demo','示範')+btn('sync4','更新')+'</div>'+'</div><div id="live4">'+live4(r)+'</div>'+
 (r.role==='proposer'?'<section><h2>提交議題</h2><textarea id="request4" maxlength="8000"></textarea>'+btn('submit4','送交擁有者審查','primary')+'</section>':'')+
 (r.role==='observer'?'':'<section><h2>提案審核</h2><p>同意後帶入工作台，仍需另行預覽與確認。</p>'+ (r.requests.map(([id,u,t,s],i)=>'<article><small>'+esc(u)+' · '+esc(s)+'</small><p class="topic4">'+esc(t)+'</p>'+(owner&&s==='pending'?btn('yes4:'+i,'同意並帶入')+btn('no4:'+i,'拒絕'):'')+'</article>').join('')||'目前沒有提案')+'</section>')+
 (owner?'<div class="split"><section><h2>政策設定</h2>'+tag(r.local?'地端限定':'依執行設定')+'<p>變更將使既有草稿失效，請先清空佇列。</p>'+field('cap4','每場計畫呼叫上限（1–12）',r.rules[1])+field('in4','每百萬輸入 Token 美元單價（0 停用）',r.rules[2])+field('out4','每百萬輸出 Token 美元單價',r.rules[3])+btn('save4','更新政策','primary')+'</section><section><h2>治理紀錄</h2>'+r.events.map(([ts,u,a,k])=>'<p>'+esc(new Date(ts*1000).toLocaleString())+' · '+esc(u)+' · '+esc(a)+' '+esc(k)+'</p>').join('')+'</section></div>':'');
}
async function act4(op,id){
 if(op==='route4'){
  const t=$('#topic').value,r=await api('route',{topic:t});
  if(!$('#topic')||$('#topic').value!==t)return;
  if(r.names){order=r.names;all('.seat').forEach(a=>a.checked=order.includes(a.value));$('#mode').value=r.mode;showorder()}
  $('#why').textContent=r.reason;return
 }
 if(op==='filter4'){scope4=id;const r=await api('observe',{scope:scope4});audit4.jobs=r.jobs;$('#live4').innerHTML=live4(r);return}
 if(op==='trace4'){selected4=id;$('#live4').innerHTML=live4(audit4);return}
 if(op==='submit4')await api('submit',{topic:$('#request4').value});
 if(op==='save4')await api('rule',{revision:audit4.rules[0],cap:+$('#cap4').value,a:+$('#in4').value,b:+$('#out4').value});
 if(['yes4','no4'].includes(op)){
   const [key,,topic]=audit4.requests[id];
   await api('resolve',{id:key,topic,status:op==='yes4'?'approved':'rejected'});
   if(op==='yes4'){tab=0;await render();$('#topic').value=topic;return}
 }
 await observatory();
}
setInterval(async()=>{
 if(tab!==7||document.hidden||!$('#live4'))return;
 const box=$('#live4');
 try{const current=scope4,r=await api('observe',{scope:current});if(box.isConnected&&scope4===current){audit4.jobs=r.jobs;$('#live4').innerHTML=live4(r)}}
 catch{if(box.isConnected)box.textContent='連線中斷，請重新登入。'}
},5000);

// Only owner sessions can fetch operational metadata. Keep open forms stable.
let pollingFleet=false;
const seatStates={waiting:'等待',calling:'執行中',saved:'已保存',recorded:'完成',unknown:'待核對'};
function seatCards(seats,now){
 return '<div class="seatboard">'+seats.map((s,i)=>{
  const dur=s.ms!=null?(s.ms/1000).toFixed(1)+'s':s.state==='calling'?Math.max(0,now-s.started)+'s':'—';
  return '<div class="seatrow '+esc(s.state)+'"><small>'+String(i+1).padStart(2,'0')+'　'+esc(s.task)+'</small><b>'+esc(s.name)+'</b><span>'+esc(seatStates[s.state])+'　'+esc(dur)+'</span></div>'
 }).join('')+'</div>'
}
function fleetPage(f){
 const active=f.jobs.filter(j=>!['unknown','blocked','cancelled'].includes(j.state));
 const tasks=[];
 const add=(op,name,detail)=>tasks.push('<button class="job" data-cmd="'+esc(op)+'"><b>'+esc(name)+'</b><span>'+esc(detail)+' →</span></button>');
 f.jobs.forEach(j=>{
  if(['unknown','blocked'].includes(j.state))add('opsRisk:'+j.id,j.num+' · 執行結果待核對','查看人工復原方式');
  else if(j.paused)add('watch:'+j.id,j.num+' · 已要求暫停','查看進度或續跑')
 });
 f.requests.forEach(r=>add('opsProposal:'+r.id,'團隊提案 · '+r.author,'檢視議題與授權範圍'));
 f.memories.forEach(m=>add('opsMemo:'+m.id,'M'+m.id+' · '+(m.key?.startsWith('decision.')?'決策':'記憶')+'待審',m.key||'未命名'));
 f.reviews.forEach(r=>add('caseOpen:'+r.id,r.id+' · '+({attention:'需要複審',open:'待驗證',upcoming:'即將到期'})[r.state],r.pending+' 項未定'));
 const running=active.flatMap(j=>j.seats).filter(s=>s.state==='calling').length;
 return '<div class="row"><h1>議會營運</h1><small id="pulse">每 2 秒更新 · '+esc(new Date(f.now*1000).toLocaleTimeString())+'</small></div>'+
 '<div class="banner"><div><small>AGENT OPERATIONS</small><h2>'+esc(data.project)+'　·　'+(data.environment.mode==='demo'?'示範':'正式')+'</h2></div><div>執行席位　<b>'+running+'</b></div><div>排隊議會　<b>'+active.filter(j=>j.state==='queued'&&!j.paused).length+'</b></div><div>待介入　<b>'+tasks.length+'</b></div></div>'+
 '<div class="opgrid"><section><div class="row"><h2>Agent 即時大盤</h2>'+btn('tab:7','歷史與用量')+'</div>'+
 (active.map(j=>'<div class="row"><small>'+esc(j.num)+' · '+(j.paused?'暫停中':j.state==='calling'?'執行中':'已排隊')+' · 每批上限 '+j.width+'</small>'+btn('watch:'+j.id,'進入議會')+'</div>'+seatCards(j.seats,f.now)).join('')||
 '<p>目前沒有執行中的議會。</p>'+btn('tab:0','召集會議','primary'))+
 (!active.length&&f.last?'<h3>最近完成 · '+esc(f.last.num)+'</h3>'+seatCards(f.last.seats,f.now)+btn('read:'+f.last.id,'查看發言'):'')+
 '</section><section><h2>人工介入中心 · '+tasks.length+'</h2>'+(tasks.join('')||'<p>目前沒有待處理事項。</p>')+'</section></div>'
}
async function refreshFleet(){
 const box=$('#fleet');
 if(!box||modal.open||document.hidden||pollingFleet)return;
 pollingFleet=true;
 try{
  const f=await api('fleet');
  if(!box.isConnected||modal.open)return;
  const focus=box.contains(document.activeElement)?document.activeElement.dataset.cmd:null;
  box.innerHTML=fleetPage(f);
  if(focus)all('#fleet button').find(b=>b.dataset.cmd===focus)?.focus({preventScroll:true})
 }catch(e){if(box.isConnected)box.innerHTML='<p role="alert">無法更新，正在重新連線。</p>'}
 finally{pollingFleet=false}
}
setInterval(refreshFleet,2000);
async function fleetAction(op,id){
 if(op==='opsRisk')return inspectJob(id);
 if(op==='opsMemo'){
  data=await api('state');
  const i=data.memories.findIndex(m=>String(m.id)===id&&m.status==='candidate');
  if(i<0)throw Error('紀錄已變動，請重新核對');
  const m=data.memories[i];
  return popup('審核 M'+id,'<small>'+esc(m.key)+' · '+esc(m.origin)+' · 來源 '+esc(m.ref||'本人')+'</small><pre>'+esc(m.body)+'</pre>'+
   (!m.key||m.key.startsWith('draft.')?'請先在 CLI 命名':(m.version===m.expected?btn('approve:'+i,'核准','primary'):btn('rebase:'+i,'重新綁定'))+btn('reject:'+i,'拒絕')))
 }
 if(op==='opsProposal'){
  const r=await api('proposal',{id});
  return popup('團隊提案 · '+r.author,'<pre>'+esc(r.topic)+'</pre><p>同意後只帶入工作台。仍需預覽並確認才執行。</p>'+btn('opsAccept:'+id,'同意並帶入','primary')+btn('opsReject:'+id,'拒絕'))
 }
 if(op==='opsAccept'||op==='opsReject'){
  const topic=modal.querySelector('pre').textContent;
  await api('resolve',{id,topic,status:op==='opsAccept'?'approved':'rejected'});
  modal.close();
  if(op==='opsAccept'){tab=0;await render();$('#topic').value=topic}
  else await refreshFleet()
 }
}

function researchPanel(){
 return `<details class="research" id="research"><summary>Research Agent　·　唯讀調查</summary>
 <p>只搜尋你輸入的公開關鍵字。請勿貼上內部資料或金鑰。</p>
 <label for="provider">搜尋服務</label><select id="provider"></select>
 <label for="keywords">公開關鍵字或 GitHub 路徑</label><input id="keywords" maxlength="180" placeholder="SQLite WAL">
 <p>讀取 GitHub 文件時，輸入 owner/repo 取得 README，或 owner/repo/src/main.py#L1-L80。每次最多 300 行、24 段，疑似敏感內容會省略。搜尋結果可累積，最多選五段。</p><p id="scope"></p><label class="chip"><input type="checkbox" id="consent">同意將關鍵字送至上方服務</label>
 <div class="actions">${btn('investigate','搜尋來源','primary')}${btn('clearSources','清除')}</div>
 <div aria-live="polite" id="results"></div></details>`
}
async function providers(){
 const box=$('#provider'),tools=await api('research_tools');
 box.innerHTML=tools.map(t=>'<option '+(t.available?'':'disabled')+' value="'+esc(t.id)+'">'+esc(t.label)+' · '+esc(t.host)+(t.available?'':'（未開放）')+'</option>').join('');
 box.value=tools.find(t=>t.available)?.id||'';
 if(!box.isConnected)return;
 $('#scope').textContent=box.value?'每次只查一個服務，可能計費。只會附上勾選的摘錄。':'連網調查預設關閉。正式模式請設定 SYNEDRIA_RESEARCH=1，地端限定模式禁止連網。';
 $('#research [data-cmd="investigate"]').disabled=!box.value;
 box.onchange=$('#keywords').oninput=()=>{$('#consent').checked=false};
}
function researchCards(rows,pick){
 return rows.map(x=>'<article><small>'+esc(x.id||x.tool)+'　·　'+esc(x.retrieved)+'</small><h3><a rel="noopener noreferrer" target="_blank" href="'+esc(x.url)+'">'+esc(x.title)+' ↗</a></h3><pre>'+esc(x.excerpt)+'</pre>'+(pick?'<label class="chip"><input type="checkbox" value="'+esc(x.ticket)+'" class="refpick">加入本場議會</label>':'<small>SHA-256　'+esc(x.sha256)+'</small>')+'</article>').join('')
}
async function investigate(){
 const box=$('#results'),button=$('#research [data-cmd="investigate"]');
 if(!$('#consent').checked)throw Error('請先確認外送目的地');
 const args={tool:$('#provider').value,query:$('#keywords').value,consent:true};
 $('#consent').checked=false;button.disabled=true;button.textContent='查詢中…';
 try{
 const rows=await api('research',args);
 box.insertAdjacentHTML('afterbegin',rows.length?'<p>'+rows.length+' 筆搜尋摘錄 · 15 分鐘內可選取。快議、圓桌、盲評在獨立提案後才提供摘錄。</p>'+researchCards(rows,true):'<p>找不到可用摘錄，請調整關鍵字。</p>')
 }catch(err){notify(err.message)}finally{button.disabled=false;button.textContent='搜尋來源'}
}

async function inspectJob(id){
 const v=await api('inspect_job',{id}), seats=v.seats;
 const starts=seats.filter(s=>s.started).map(s=>s.started);
 const zero=Math.min(...starts), span=Math.max(1,...seats.filter(s=>s.started).map(s=>s.started-zero+(s.elapsed_ms||0)/1000));
 const list=x=>x==null?'未記錄':esc(x.join('、')||'無');
 const label=a=>a==='retry'?'重試原席':a==='skip'?'略過這次互評':'由 '+a.slice(8)+' 代評';
 function diag(s){
  const d=s.diagnostic;
  return esc([s.error,d?.category,d&&'退出碼 '+(d.exit_code??'未知'),d&&'輸入／輸出字元 '+(d.input_chars??'?')+' / '+(d.output_chars??'?')].filter(Boolean).join(' · '));
 }
 popup('席位與時間軸',tag(v.state)+' '+esc(v.reason)+'<details><summary>原始議題</summary><pre>'+esc(v.topic)+'</pre></details><p>時間軸依最後一次呼叫的起始秒數及耗時繪製。展開各席可查看輸入來源編號與暫存回答。</p>'+
 seats.map((s,i)=>'<details class="seatTrace" '+(i===v.index?'open':'')+'><summary>'+esc((i+1)+' · '+s.name+' '+s.task)+' '+tag(s.skipped?'已略過':s.delegate?'代評 '+s.delegate+' · '+s.state:s.state||'未開始',s.state==='unknown')+' '+(s.elapsed_ms==null?'':(s.elapsed_ms/1000).toFixed(2)+'s')+'</summary>'+
 '<p>嘗試 '+esc(s.attempts||0)+' 次 · '+(s.started?esc(new Date(s.started*1000).toLocaleTimeString()):'—')+' '+diag(s)+'</p>'+
 '<small>本次 · '+esc(s.usage?.join(' / ')||'Token 未知')+' · '+(s.cost_usd==null?'費用未知':'USD '+s.cost_usd.toFixed(5))+'</small><br>'+
 (s.previous||[]).map(p=>'<small>前次 '+esc(p.attempts)+' '+diag(p)+'</small><br>').join('')+
 '<p>核准記憶 '+list(s.memory)+' · 研究摘錄 '+list(s.research)+' · 案件證據 '+list(s.evidence)+' · 討論訊息 '+esc(s.messages??'未知')+'</p>'+
 (s.answer?'<pre>'+esc(s.answer)+'</pre>':'')+'</details>'+
 (s.started?'<svg width="100%" height="7"><rect fill="#c397ff" rx="3" height="6" x="'+100*(s.started-zero)/span+'%" width="'+Math.max(.3,(s.elapsed_ms||0)/10/span)+'%"/></svg>':'')).join('')+
 (v.choices.length?'<h3>處理第 '+(v.index+1)+' 步 · '+esc(seats[v.index].name)+'</h3>'+v.choices.map(a=>'<button type="button" class="resolveSeat">'+esc(label(a))+'</button>').join(''):v.state==='unknown'?'<p>目前無法單席復原。請核對原環境與工作區，停止服務後再評估指令列復原的重複計費風險。</p><pre>synedria recover '+esc(id)+'</pre>':''));
 if(v.closure)$('#err').insertAdjacentHTML('beforebegin','<p>'+esc(new Date(v.closure.at*1000).toLocaleString())+' · '+esc(v.closure.previous)+' · '+esc(v.closure.reason)+'</p>');
 if(['blocked','unknown','queued'].includes(v.state)){
  $('#err').insertAdjacentHTML('beforebegin','<p>結案將保留紀錄，無法繼續這個任務。已送出的請求仍可能計費。</p><button id="closeJob7">結案，不重送</button>');
  $('#closeJob7').onclick=async ev=>{
   if(!confirm(document.documentElement.lang==='en'?'Permanently close this job and retain its records?':'確認永久結案並保留現有紀錄？'))return;
   ev.target.disabled=true;
   try{await api('close_job',{id,revision:v.revision,confirm:true});modal.close();await render();notify('已人工結案')}
   catch(e){notify(e.message)}
  };
 }
 all('.resolveSeat').forEach((b,i)=>b.onclick=()=>{
  const action=v.choices[i];
  popup('確認復原 · '+label(action),'<p>'+esc(id)+' · 第 '+(v.index+1)+' 步 '+esc(seats[v.index].name)+'</p><p>原請求可能已計費。確認後沿用已保存回答，執行所選操作並繼續後續步驟，可能再次計費。略過或代評會標記降級，代評者將收到此輪討論與證據。</p><button id="acceptSeat" class="primary">接受費用風險並繼續</button>');
  $('#acceptSeat').onclick=async ev=>{
   ev.target.disabled=true;
   try{await api('resolve_seat',{id,action,revision:v.revision,accept_cost:true});modal.close();await render();notify('已排入復原佇列')}
   catch(err){notify(err.message)}
  };
 });
}

function integrity5(show){
 const s=data.safety;
 if(!s.ok)return '<section>'+tag('自動記憶暫停',true)+' '+esc(s.error)+'</section>';
 if(!s.notice)return show?'<p>'+tag('記憶索引與版本鏈檢查通過')+'</p>':'';
 return '<section>'+tag('還原後待確認',true)+'<p>快照建立於 '+esc(new Date(s.notice.created*1000).toLocaleString())+'，可能缺少後續決策。請與最新紀錄比對。確認前會議自動記憶注入暫停。</p>'+btn('acceptRestore','已核對還原點')+'</section>'
}
function health5(only=false){
 const items=Object.entries(data.health).filter(([,s])=>!only||s.wait);
 if(only&&!items.length)return '';
 const alternatives=data.agents.filter(a=>a.enabled&&a.line&&!data.health[a.name]?.wait);
 return '<section><small>AGENT HEALTH　/　最近 30 場任務中的正式呼叫</small><h2>席位健康</h2>'+
 (items.map(([name,s])=>'<div class="row"><b>'+esc(name)+'</b>'+tag(s.signal||'觀察中',!!s.wait)+'<span>'+s.failures+' 次異常 / '+s.calls+' 次紀錄</span>'+(s.wait?'<strong>暫停新會議約 '+Math.ceil(s.wait/60)+' 分</strong>':'')+'</div>').join('')||'<p>尚無正式呼叫紀錄。</p>')+
 (items.some(([,s])=>s.wait)?'<p>新 Studio 會議請取消勾選暫停席位。可考慮 '+esc(alternatives.map(a=>a.name).join('、')||'稍後再試')+'。保護期為本機估計，無法查詢供應商餘額。</p>':'')+'</section>'
}
function decisionDiff(m){
 const old=data.memories.find(x=>x.id===m.base&&x.key===m.key);
 if(!old)return '';
 const a=unpack(old.body),b=unpack(m.body);
 return '<details><summary>與 M'+old.id+' 比較</summary>'+labels.filter(k=>a[k]!==b[k]).map(k=>'<p>'+k+'　<del>'+esc(a[k]||'—')+'</del> → '+esc(b[k]||'—')+'</p>').join('')+'</details>'
}
async function report5(id){
 const p=await api('report5',{id});
 data=await api('state');
 const last=p.turns.at(-1),refs=p.sources,active=data.memories.find(m=>m.key==='decision.'+id&&m.status==='approved');
 const cite=t=>t.citations.map(q=>tag(q.id+(q.matched?' 逐字相符':' 引文待查'),!q.matched)).join(' ');
 const changes=p.turns.filter(t=>t.label==='交叉評論'&&!t.skipped);
 const options=(arr)=>arr.map(x=>'<option>'+esc(x)+'</option>').join('');
 const summary=last.text.split('\n').filter(l=>l.trim()).slice(0,3).join('\n').slice(0,720);
 const count=p.turns.filter(t=>t.skipped).length;
 popup('決策報告',btn('lab:'+id,'反思與重演')+' <small>'+esc(id)+'　/　'+esc(p.status)+'</small><h3>'+esc(p.topic.split('\n')[0])+'</h3>'+
 (count?tag('人工略過 '+count+' 席次，請勿計入共識',true):'')+
 '<article class="doc">'+markdown(summary)+'<details><summary>完整末席發言</summary>'+markdown(last.text)+'</details>'+cite(last)+'</article>'+
 '<div class="actions">'+btn('read:'+id,'完整討論')+btn('opsRisk:'+id,'時間軸')+btn('decide:'+id,active?'修訂決策':'記錄決策','primary')+'</div>'+
 '<h3>觀點演變</h3>'+p.groups.map(g=>'<details><summary>'+esc(g[0].name)+'　'+esc(g.map(t=>t.skipped?'人工略過':t.label).join(' → '))+'</summary><div class="grid">'+g.map(t=>'<article class="doc"><small>'+esc(t.label)+'</small>'+markdown(t.text)+cite(t)+'</article>').join('')+'</div></details>').join('')+
 (changes.length?'<details><summary>標記立場變化</summary><select id="changedSeat">'+changes.map(t=>'<option value="'+t.step+'">'+esc(t.name)+'</option>').join('')+'</select><textarea id="changeNote" placeholder="原立場、改變或維持的理由"></textarea><button id="changeSave">記錄觀察</button></details>':'')+
 '<h3>證據帳本 · '+refs.length+' 筆來源</h3><p>逐字相符只檢查引文。支持程度由你判讀，所有紀錄只追加，不會自動成為核准記憶。</p>'+
 (refs.length?'<details><summary>新增主張與判讀</summary><select id="ref5">'+options(refs.map(r=>r.id))+'</select><div id="passage5"></div><label>原文引句（至少 8 字）</label><textarea id="quote5"></textarea>'+field('claim5','主張')+'<select id="verdict5">'+options(['待查','支持','矛盾','不足'])+'</select>'+field('why5','判讀理由')+'<button id="saveClaim">保存判讀</button></details>':'')+
 (active?'<h3>決策回訪 · M'+active.id+'</h3><pre>'+esc(active.body)+'</pre>'+decisionDiff(active)+'<select id="out5">'+options(['無法判定','符合','部分符合','推翻'])+'</select><textarea id="actual5" placeholder="實際結果及對後續決策的影響"></textarea><button id="saveOutcome">回填結果</button>':'')+
 '<h3>人工紀錄 · '+p.entries.length+'</h3>'+p.entries.slice().reverse().map(r=>'<article><small>#'+r.number+'　'+esc(r.at)+'</small><h3>'+esc(r.source||r.name||'M'+r.memory)+'　'+esc(r.verdict||'觀點變化')+'</h3>'+esc(r.claim)+(r.quote?'<blockquote>'+esc(r.quote)+'</blockquote><details><summary>查閱來源</summary>'+researchCards(refs.filter(x=>x.id===r.source),false)+'</details>':'')+'<p>'+esc(r.note)+'</p></article>').join(''));
 const save=async fields=>{try{await api('record5',{id,revision:p.entries.length,...fields});await report5(id);notify('已追加紀錄')}catch(err){notify(err.message)}};
 if(refs.length){
  const select=$('#ref5');
  select.onchange=()=>{const ref=refs[select.selectedIndex];$('#passage5').innerHTML=researchCards([ref],false);$('#quote5').value=ref.excerpt};select.onchange();
  $('#saveClaim').onclick=()=>save({kind:'claim',source:select.value,verdict:$('#verdict5').value,note:$('#why5').value,claim:$('#claim5').value,quote:$('#quote5').value});
 }
 if(changes.length)$('#changeSave').onclick=()=>save({kind:'change',step:Number($('#changedSeat').value),note:$('#changeNote').value});
 if(active)$('#saveOutcome').onclick=()=>save({kind:'outcome',memory:active.id,verdict:$('#out5').value,note:$('#actual5').value});
}

function picker6(id){
 const choices=data.strategies.filter(x=>x.state==='approved');
 return '<label for="'+id+'">策略記憶 · 快議、圓桌、盲評的首輪後使用</label><select id="'+id+'"><option value="">不套用策略</option>'+
 choices.map(x=>'<option value="'+esc(x.key)+'">'+esc(x.text)+' · '+esc(x.source.slice(0,6))+'</option>').join('')+'</select>';
}
const stages6={candidate:'待審',approved:'已核准',rejected:'已退回',revoked:'已撤銷'};
async function library6(){
 data=await api('state');
 popup('策略記憶','<small>STRATEGY MEMORY　/　'+esc(data.project)+'</small><p>僅限本人使用。核准後仍需逐場選用，撤銷後不可再套用。</p>'+
 (data.strategies.map(r=>{
  const review=a=>btn('review6:'+a+':'+r.source+':'+r.key,({approved:'核准',rejected:'退回',revoked:'撤銷'})[a]);
  return '<article>'+tag(stages6[r.state])+' <small>'+esc(r.source)+'</small><h3>'+esc(r.text)+'</h3>'+esc(r.reason)+' · 步驟 '+esc(r.steps.join('、'))+'<p>'+
   scores7(r.ratings)+r.history.map(h=>stages6[h.state]+' '+new Date(h.at*1000).toLocaleString()).join(' → ')+'</p><div class="actions">'+btn('lab:'+r.source,'來源會議')+
   (r.state==='candidate'?review('approved')+review('rejected'):r.state==='approved'?review('revoked'):'')+'</div></article>'
 }).join('')||'<p>開啟已完成的議會，從「反思與重演」送審第一條策略。</p>'));
}
function scores7(s){
 return s?'人工回填 '+s.n+' 場 · 較佳 '+s.better+' · 持平 '+s.tie+' · 較差 '+s.worse+' · 無法判定 '+s.inconclusive+' · 另有條件變更 '+s.mixed+'<br>':'尚無重演回填<br>';
}
function usage7(m){
 return '<p>供應商回報 · '+(m.tokens==null?'Token 未知':m.tokens+' token ('+m.token_reports+'/'+m.calls+')')+' · '+(m.usd==null?'費用未知':'USD '+m.usd.toFixed(5)+' ('+m.cost_reports+'/'+m.calls+')')+'</p>';
}
function conditions7(r){
 const names={strategy:'策略',models:'席位設定',mode:'模式',language:'語言',version:'版本',memory:'記憶與額度',parallel:'平行度',sources:'來源',notes:'會中補充',interventions:'人工介入'};
 const labels={better:'較佳',tie:'持平',worse:'較差',inconclusive:'無法判定'};
 let header='<p>變更項目　'+(r.changes.map(k=>tag(names[k]||k,k!=='strategy')).join(' ')||'未見設定差異')+'</p>';
 if(!r.strategy||!r.changes.includes('strategy'))return header;
 if(r.grade)return header+'<p>'+tag(labels[r.grade.rating])+' '+esc(r.grade.note)+'</p>';
 return header+'<details><summary>回填策略效果</summary><p>與原場相比，結果是否更有用？每場限一次，僅供人工參考。</p><select id="rating7">'+Object.entries(labels).map(([k,v])=>'<option value="'+k+'">'+v+'</option>').join('')+'</select><textarea id="note7" maxlength="400" placeholder="請填寫評分依據"></textarea><button id="grade7">確認評分</button></details>';
}
async function lab6(id){
 const r=await api('reflect6',{id});
 data=await api('state');
 const compare=(label,sid,x)=>'<article><small>'+label+' · '+esc(x.version)+'</small><h3>'+esc(x.strategy?.text||'未套用策略')+'</h3><p>互評 '+x.review+' · 略過或代評 '+x.gaps+' · 引文待查 '+x.mismatch+' · 記憶 '+x.memory+' 筆 · 平行 '+x.parallel+'</p>步驟耗時加總 '+(x.ms/1000).toFixed(1)+' 秒'+usage7(x.metering)+'<pre>'+esc(x.answer)+'</pre>'+btn('report5:'+sid,'決策報告')+'</article>';
 popup('反思與重演','<div class="row"><small>REFLECTION AGENT　/　'+esc(id)+'</small>'+btn('library6','策略記憶')+'</div>'+
 '<h3>'+esc(r.topic.split('\n')[0].slice(0,100))+'</h3><p>本機規則檢查 · '+r.review+' 則互評 · '+r.sources+' 筆研究摘錄 · 未呼叫模型</p>'+
 (r.original?'<h3>原場與重演</h3>'+conditions7(r)+'<p>括號為已回報次數／嘗試次數，未含未回報的費用及額外快取欄位。模型實際版本可能不同，評分無法證明因果。</p><div style="display:grid;grid-template-columns:repeat(auto-fit,minmax(min(100%,290px),1fr));gap:10px">'+compare('原場',r.replay,r.original)+compare('重演',id,r)+'</div>':'')+
 r.findings.map(f=>{
  const known=data.strategies.find(x=>x.source===id&&x.rule===f.rule);
  return '<article><div class="row"><small>步驟 '+esc(f.steps.join('、'))+'　/　'+esc(f.reason)+'</small>'+(known?tag(stages6[known.state]):btn('review6:candidate:'+id+':'+f.rule,'送審策略'))+'</div><p>'+esc(f.text)+'</p></article>'
 }).join('')+
 (r.eligible?'<h3>Council Replay · 重演議會</h3><p>沿用原題、席位與當時的研究摘錄。排除舊回答、後續結果及專案記憶。確認後使用目前模型，可能計費。</p>'+
 picker6('replayStrategy')+'<div class="actions">'+btn('rerun6:'+id,'預覽重演 →','primary')+btn('report5:'+id,'核對原場')+'</div>'+
 '<details><summary>另請一席反思流程</summary>只取流程統計，不含原題及答案。<select id="critic">'+r.roster.map(n=>'<option>'+esc(n)+'</option>').join('')+'</select>'+btn('model6:'+id,'預覽單席反思')+'</details>':'<p>僅同模式的 Studio 原始快議、圓桌與盲評可另行重演，不含技能、延續及案件。</p>'));
 if($('#grade7'))$('#grade7').onclick=async()=>{
  try{await api('grade7',{id,rating:$('#rating7').value,note:$('#note7').value});await lab6(id)}
  catch(e){notify(e.message)}
 };
}
