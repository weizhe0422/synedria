// Translate exact interface labels locally. Never send documents, prompts or drafts to a translator.
(()=>{
 'use strict';
 const translations={
  "私人工作區":"Private workspace",
  "Agent 即時大盤":"Live agent dashboard",
  "保存判讀":"Save assessment",
  "保留決策，也保留當時的理由。":"Keep decisions and the reasoning behind them.",
  "個性與行為":"Personality and behavior",
  "內容 SHA-256":"Content SHA-256",
  "內容（摘錄需為原文連續片段）":"Content (use a continuous excerpt)",
  "原文引句（至少 8 字）":"Exact quote (at least 8 characters)",
  "啟用案件簿":"Enable incidents",
  "回填對象":"Review target",
  "回填結果":"Record outcome",
  "執行路徑":"Execution path",
  "完整末席發言":"Full final response",
  "席位健康":"Seat health",
  "建立案件":"Create incident",
  "提交議題":"Submit question",
  "提案審核":"Review proposals",
  "政策設定":"Policy",
  "新增主張與判讀":"Add claim and verdict",
  "查閱來源":"View source",
  "核對主持結論":"Check chair summary",
  "案件簿":"Incident log",
  "標記立場變化":"Mark a change of position",
  "模型介面":"Model adapter",
  "模型用量":"Model usage",
  "決策回填":"Decision outcome",
  "治理紀錄":"Governance history",
  "知識檢索":"Search knowledge",
  "組合證據 · 最多 8 份":"Combine up to eight sources",
  "翻出這個案例後，有改變做法嗎？":"Did this incident change your approach?",
  "觀點演變":"Viewpoint changes",
  "記錄觀察":"Record observation",
  "議會動態":"Activity",
  "選用文字附件（UTF-8，最多 8,000 字）":"Optional UTF-8 attachment, up to 8,000 characters",
  "依時間重演":"Replay as of a date",
  "儲存":"Save",
  "儲存到本機":"Save locally",
  "全部":"All",
  "匯入多份附件":"Import attachments",
  "召集會議":"Start a meeting",
  "同意並帶入":"Accept and include",
  "報告與回訪":"Report and review",
  "完整討論":"Full discussion",
  "已核對還原點":"Confirm restored snapshot",
  "待複審":"Pending review",
  "找相似案件":"Related incidents",
  "拒絕":"Reject",
  "搜尋來源":"Search sources",
  "摘錄為候選":"Propose excerpt",
  "新增候選":"New candidate",
  "更新政策":"Update policy",
  "更新結果或修訂":"Add outcome or revision",
  "查看發言":"Read responses",
  "查閱原會議":"Open original meeting",
  "核對引文":"Check citations",
  "標記已檢視，保留警示":"Mark reviewed and retain alert",
  "檢視證據":"Inspect evidence",
  "檢閱檔案":"Review file",
  "歷史與用量":"History and usage",
  "用這份證據盲評":"Blind review with this evidence",
  "真實":"Live",
  "確認追加":"Confirm addition",
  "設定 Muse":"Set up Muse",
  "議會回放":"Council playback",
  "返回":"Back",
  "返回原案":"Back to source",
  "返回案件":"Back to incident",
  "追加紀錄":"Append entry",
  "送交擁有者審查":"Send for owner review",
  "送交決策簿":"Add to decision log",
  "進入議會":"Open council",
  "重新檢查":"Recheck",
  "重新綁定":"Rebind",
  "預覽行號與內容":"Preview lines",
  "預覽資料與呼叫次數":"Preview contents and call count",

  '登入工作台':'Sign in to Studio','登入':'Sign in','登出':'Sign out','Studio 登入碼':'Private Studio token',
  '輸入本機 Studio 登入碼。若需要查看，請在終端機執行':'Enter the private token. To view it, run this in a terminal.',
  '若從原始碼啟動，請在專案內執行':'From a source checkout, run','。':'.',
  'NYX　/　議會夜梟':'NYX　/　Council owl','工作台':'Workspace','成員管理':'Agents','會議紀錄':'Meetings',
  '專案記憶':'Project memory','備份':'Backups','決策簿':'Decisions','事故案件':'Incidents','監控中心':'Observatory',
  '議會營運':'Operations','執行環境':'Environment','示範模式 · 不呼叫模型':'Demo · No model calls',
  '正式模式 · 確認後可能計費':'Live · Confirmation may incur charges','預演 · 不呼叫模型':'Preview · No model calls',
  '可選成員':'Available seats','歷史會議':'Meetings','排隊或執行':'Active','新增會議':'New meeting','議題':'Question',
  '輸入問題、已知條件與希望取得的結果':'Describe the question, constraints and desired outcome',
  '最多 8,000 字。請先移除敏感資料。':'Up to 8,000 characters. Remove sensitive data first.',
  'Research Agent　·　唯讀調查':'Research Agent · Read-only','搜尋服務':'Search service',
  '只搜尋你輸入的公開關鍵字。請勿貼上內部資料或金鑰。':'Only search for public keywords. Keep internal data and credentials out.',
  '公開關鍵字或 GitHub 路徑':'Public keywords or GitHub path','清除':'Clear','搜尋':'Search',
  '策略記憶 · 快議、圓桌、盲評的首輪後使用':'Strategy · Applied after independent proposals',
  '不套用策略':'No strategy','模型輸出語言':'Model response language','依原題自動判斷':'Match the question',
  '核准記憶額度':'Approved memory budget','標準 · 5 筆 / 1,200 字':'Standard · 5 items / 1,200 characters',
  '不帶記憶':'No memory','擴充 · 12 筆 / 7,200 字（可能增加費用）':'Expanded · 12 items / 7,200 characters (may cost more)',
  '討論方式':'Discussion format','快議':'Quick','圓桌':'Roundtable','盲評':'Blind review','辯論':'Debate','分工':'Team','單席':'Solo',
  '只呼叫一位成員':'One respondent','各自提案，首席總結':'Independent proposals, then synthesis',
  '具名交叉評論，首席總結':'Named peer reviews, then synthesis','至少三個不同後端，排除自評':'Three or more distinct backends. No self-review.',
  '四席依序為正方、反方、查核、裁決':'Four seats in order · pro, con, review and ruling',
  '首席拆解及整合，末席驗收':'The chair assigns and combines work. The last seat checks it.',
  '參與成員 · 按勾選順序排席':'Seats · Selection order determines speaking order',
  '建議流程':'Suggest a format','推薦快議成員':'Suggest seats','預覽會議':'Preview meeting','會議動態':'Activity',
  '尚無任務。確認第一場會議後，這裡會顯示進度。':'Confirm a meeting to see progress here.',
  '工程審查':'Engineering review','產品決策':'Product decision','事故研判':'Incident analysis',
  '更新':'Refresh','關閉':'Close','取消':'Cancel','編輯':'Edit','建立分身':'Duplicate','新增成員':'Add agent',
  '管理角色、行為與開會權限。':'Manage roles, behavior and meeting permissions.',
  '用議題或會議 ID 搜尋':'Search by topic or meeting ID','可開會':'Available','停用':'Disabled',
  '僅 CLI':'CLI only','會議確認':'Confirm meeting','確認執行':'Confirm and run','進入即時議會':'Open live council',
  '即時議會':'Live council','下一批前暫停':'Pause before next batch','繼續議會':'Resume','確認補充':'Share note',
  '完整發言':'Transcript','記錄決策':'Record decision','邀請其他成員另議':'Invite different seats',
  '開啟發言':'View transcript','延續':'Follow up','轉辯論':'Start debate','席位與時間軸':'Seats and timing',
  '核對與結案':'Inspect or close','結案，不重送':'Close without resending','原始議題':'Original question',
  '結案將保留紀錄，無法繼續這個任務。已送出的請求仍可能計費。':'Closing is permanent. Records are retained. Prior calls may still incur charges.',
  '重試原席':'Retry original seat','略過這次互評':'Skip this review','接受費用風險並繼續':'Accept billing risk and continue',
  '本機還原點':'Local restore points','立即備份':'Back up now','驗證還原':'Test restore','還原演練':'Restore rehearsal',
  '服務每兩分鐘檢查一次，距上次快照滿一小時且佇列空閒時備份。保留最近 48 份自動備份，手動備份另存。請另外保存一份離機副本。':'Every two minutes, Studio checks if an hourly backup is due and the queue is idle. It keeps 48 automatic backups and all manual copies. Keep an offline copy too.',
  '建立時還原演練通過':'Restore passed at creation','舊快照 · 未記錄演練':'Legacy snapshot · No test recorded',
  '反思與重演':'Reflection and replay','策略記憶':'Strategies','決策報告':'Decision report','原場與重演':'Original and replay',
  '回填策略效果':'Rate this strategy','確認評分':'Save rating','請填寫評分依據':'Explain your rating',
  '與原場相比，結果是否更有用？每場限一次，僅供人工參考。':'Was the replay more useful? One human rating per replay.',
  '送審策略':'Submit strategy','來源會議':'Source meeting','未套用策略':'No strategy applied',
  '預覽重演 →':'Preview replay →','核對原場':'Check original','另請一席反思流程':'Ask a seat to review the process',
  '預覽單席反思':'Preview reflection','核准':'Approve','退回':'Reject','撤銷':'Revoke','較佳':'Better','持平':'Tie','較差':'Worse','無法判定':'Inconclusive',
  'Council Replay · 重演議會':'Council Replay','沿用原題、席位與當時的研究摘錄。排除舊回答、後續結果及專案記憶。確認後使用目前模型，可能計費。':'Reuse the question, seats and frozen research. Excludes prior answers, outcomes and project memory. Current models may incur charges on confirmation.',
  '僅限本人使用。核准後仍需逐場選用，撤銷後不可再套用。':'Private to the owner. Choose approved strategies per meeting. Revoked strategies cannot be reapplied.',
  '括號為已回報次數／嘗試次數，未含未回報的費用及額外快取欄位。模型實際版本可能不同，評分無法證明因果。':'Coverage shows reports per attempt. Missing charges and cache fields are excluded. Model versions can change. Ratings cannot establish causality.'
 };
 const button=document.getElementById('locale');
 let en=false;
 try{en=localStorage.getItem('synedria-ui')==='en'}catch{}
 const seen=new WeakMap();
 const skip='pre,code,.doc,blockquote,.cut,.chip,textarea,[contenteditable],#feed,#issue,#notes,#partial,#order,script,style';
 const allowed='[data-ui],h1,h2,h3,button,label,small,summary,option,.number,.empty,#modehint,.login p,dialog p,#research p,section>p';
 function apply(node){
  if(node.nodeType===3){
   const el=node.parentElement;
   if(!el||el===button||!el.matches(allowed)||el.closest(skip))return;
   const saved=seen.get(node);
   const source=saved && node.data===saved.en?saved.zh:node.data;
   const key=source.trim();
   if(!Object.hasOwn(translations,key))return;
   if(el.tagName==='OPTION'&&!el.hasAttribute('value'))el.value=el.value;
   const translated=source.replace(key,translations[key]);
   seen.set(node,{zh:source,en:translated});
   const next=en?translated:source;
   if(next!==node.data)node.data=next;
  }else if(node.nodeType===1 && !node.matches('script,style')){
   if(node.hasAttribute('placeholder')){
    const original=seen.get(node)?.placeholder||node.placeholder;
    seen.set(node,{placeholder:original});
    node.placeholder=en&&Object.hasOwn(translations,original)?translations[original]:original;
   }
   for(const child of node.childNodes)apply(child);
  }
 }
 function redraw(){
  document.documentElement.lang=en?'en':'zh-Hant';
  button.textContent=en?'繁中':'EN';
  apply(document.body);
 }
 button.onclick=()=>{
  en=!en;
  try{localStorage.setItem('synedria-ui',en?'en':'zh-Hant')}catch{}
  redraw();
 };
 new MutationObserver(changes=>{
  for(const r of changes)for(const node of r.addedNodes)apply(node);
 }).observe(document.body,{childList:true,subtree:true});
 redraw();
})();
