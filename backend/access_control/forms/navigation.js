async function start(){st=await (await fetch('/auth/state',{cache:'no-store'})).json();
 if(location.pathname==='/account'&&st.logged)return show('account');
 if(st.logged&&location.pathname==='/login'){location.replace('/');return;}
 show(st.account?'login':'setup');}
document.addEventListener('click',(e)=>{const g=e.target.dataset.go;if(g)show(g);});
