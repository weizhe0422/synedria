const $=s=>document.querySelector(s);
const modes=[
[['Quick','快議'],['Compare first impressions','快速對照初步看法'],['Each seat proposes independently. The first seat summarizes the differences without a review round.','各席獨立提案，首席直接整理差異，省去互評。'],['Propose|Summarize','獨立提案|主持總結']],
[['Roundtable','圓桌'],['See who disagrees and why','看見分歧與理由'],['Participants critique named proposals before the host synthesizes the discussion.','成員具名交叉評論，主持人整理共識、歧見與待查項目。'],['Propose|Review peers|Synthesize','各自提案|具名互評|整合']],
[['Blind review','盲評'],['Read the idea before the name','先看內容再看名字'],['At least three distinct backends review anonymized peer proposals. Original authors remain recorded locally.','至少三種不同後端，互評時隱去提案者名稱。本機仍保存原作者。'],['Propose|Review anonymously|Summarize','各自提案|匿名互評|總結']],
[['Debate','辯論'],['Put one claim to the test','檢驗一個主張'],['Four seats argue for and against a claim, examine the evidence supplied, then give a verdict.','四席依序正反立論、檢視所提供的證據，最後提出裁決。'],['Pro and con|Review evidence|Verdict','正反立論|查核論據|裁決']],
[['Team','分工'],['Divide a written assignment','分工完成文字交付'],['The host breaks down the work, contributors draft their parts and a reviewer checks the result before integration.','主持人拆解任務，成員分別撰稿，經驗收後整合。'],['Assign|Draft and review|Integrate','拆解分派|撰稿與驗收|整合']],
[['Solo','單席'],['Ask one specialist','請一位專家回答'],['Use one call for a focused question. Review the proposed route before confirming.','適合解釋與摘要。檢查建議席位，確認後才開始。'],['Preview|Answer','預覽|回答']],
];
let lang=0,active=0;
function choose(i){
 active=i;
 $('#choices').replaceChildren(...modes.map((x,j)=>{
 const b=document.createElement('button');b.textContent='0'+(j+1)+'    '+x[0][lang];b.setAttribute('aria-pressed',i===j);b.onclick=()=>{choose(j);$('#choices').children[j].focus({preventScroll:true})};return b;
 }));
 const x=modes[i];$('#count').textContent='0'+(i+1)+' / 06';$('#title').textContent=x[1][lang];$('#desc').textContent=x[2][lang];
 $('#steps').replaceChildren(...x[3][lang].split('|').map(s=>{let li=document.createElement('li');li.textContent=s;return li}));
}
const labels=[...document.querySelectorAll('[data-zh]')];labels.forEach(n=>n.dataset.en=n.textContent);
function translate(){
 document.documentElement.lang=lang?'zh-Hant':'en';labels.forEach(n=>n.textContent=lang?n.dataset.zh:n.dataset.en);$('#lang').textContent=lang?'EN':'繁中';choose(active);
 document.querySelectorAll(".benchLink").forEach(a=>a.href="benchmark.html"+(lang?"#zh":""));
}
$('#lang').onclick=()=>{lang=1-lang;translate()};
if(navigator.language.toLowerCase().startsWith('zh'))lang=1;
translate();
if(location.hostname==='synedria.weizhe-chang.chatgpt.site')$('#command').textContent='curl -fsSL https://synedria.weizhe-chang.chatgpt.site/install.sh | sh';
const curl=$('#command').textContent;
document.querySelectorAll('[data-method]').forEach(b=>b.onclick=()=>{
 const zip=b.dataset.method==='zip';$('#zip').hidden=!zip;$('#curl').hidden=zip;
 $('#command').textContent=zip?'cd ~/Downloads/synedria && sh install.sh':curl;
 document.querySelectorAll('[data-method]').forEach(n=>n.setAttribute('aria-pressed',n===b));$('output').textContent='';
});
$('#copy').onclick=async()=>{
 try{await navigator.clipboard.writeText($('#command').textContent);$('output').textContent=lang?'已複製指令':'Command copied'}
 catch{let r=document.createRange();r.selectNodeContents($('#command'));let sel=getSelection();sel.removeAllRanges();sel.addRange(r);$('output').textContent=lang?'請手動複製選取的指令':'Select Copy to finish'}
 setTimeout(()=>$('output').textContent='',3200);
};
