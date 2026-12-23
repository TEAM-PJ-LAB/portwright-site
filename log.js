/* Draws entries of progress.json. Used by index.html (newest six) and progress.html (all). */
const LOG_TAG={en:{test:'Test',key:'Key result',lost:'Lost or no clear win',prelim:'Preliminary',build:'Build',doc:'Documents',next:'Next'},
  ko:{test:'시험',key:'핵심 결과',lost:'뒤지거나 우위 없음',prelim:'잠정',build:'개발',doc:'문서',next:'예정'}};
function drawLog(root,list,lang){
  const i=lang==='ko'?1:0,ko=i===1,mk=(t,c,x)=>{const e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e};
  const name=n=>ko?n.replace('AI coding agent','AI 코딩 에이전트').replace('(no model)','(모델 없음)'):n;
  root.textContent='';
  list.forEach(e=>{
    const li=mk('li',e.tag),nx=e.tag==='next',tm=mk('time',null,nx?(ko?'예정':'Next'):e.date.replace(/-/g,'. '));tm.dateTime=e.date;
    if(nx)tm.append(mk('small',null,(ko?'등록 ':'planned ')+e.date.slice(5).replace('-','. ')));
    if(e.e)tm.append(mk('small',null,(ko?'엔진 ':'engine ')+e.e));
    const b=mk('div','body'),h=mk('h3',null,e.t[i]);h.append(mk('span','tag',LOG_TAG[ko?'ko':'en'][e.tag]));b.append(h);
    if(e.b){const d=mk('div','duel');e.b.forEach(([n,ok,bad])=>{const r=mk('div',n.startsWith('Portwright')?'me':'');r.append(mk('span',null,name(n)));
        const t=mk('span','trk'),g=mk('i'),w=mk('i','w');g.style.width=ok/e.n*100+'%';w.style.width=bad/e.n*100+'%';t.append(g,w);
        r.append(t,mk('span','v',ko?`정상 ${ok}, 오류 ${bad}`:`${ok} right, ${bad} wrong`));d.append(r)});
      b.append(d)}
    b.append(mk('p',null,e.r[i]));
    if(e.l){const p=mk('p'),a=mk('a',null,ko?'출력 예시 보기':'See the output');a.href=e.l;p.append(a);b.append(p)}
    li.append(tm,mk('span','dot'),b);root.append(li)});
}
