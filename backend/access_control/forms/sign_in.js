$('#f-login').onsubmit=async(e)=>{e.preventDefault();const r=await post('/auth/login',vals(e.target));if(r.ok)location.replace('/');else msg(r.note||'로그인하지 못했습니다');};
$('#f-setup').onsubmit=async(e)=>{e.preventDefault();const v=vals(e.target);if(v.pw!==v.pw2)return msg('비밀번호 두 칸이 다릅니다');const r=await post('/auth/setup',v);if(r.ok)location.replace('/');else msg(r.note||'만들지 못했습니다');};
