const $=(s)=>document.querySelector(s),msg=(t,ok)=>{const m=$('#msg');m.textContent=t||'';m.className=ok?'ok':'';if(t)m.scrollIntoView({block:'nearest'});};
const post=async(u,b)=>{const r=await fetch(u,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(b||{})});let j={};try{j=await r.json();}catch(e){}return j;};
const vals=(f)=>Object.fromEntries(new FormData(f).entries());
let st={};
