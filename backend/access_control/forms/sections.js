function show(name){['login','setup','forgot','account'].forEach((n)=>{$('#s-'+n).hidden=n!==name;});msg('');
 $('#lead').textContent=name==='setup'?'관리자 계정 만들기':name==='forgot'?'비밀번호를 잊었을 때':name==='account'?'계정 관리':'로그인해야 볼 수 있습니다';
 if(name==='forgot')$('#forgot-note').textContent=st.mail?'정해 둔 주소로 아이디와 1회용 코드를 보냅니다. 비밀번호는 서버에 저장돼 있지 않아 보낼 수 없고, 받은 코드로 새 비밀번호를 정합니다.':'메일 설정이 아직 없습니다. 로그인한 뒤 계정 관리에서 메일 설정을 해 두어야 메일을 받을 수 있습니다.';
 if(name==='account'){if(st.id)$('#f-change').elements.id.value=st.id;mailForm();}}
