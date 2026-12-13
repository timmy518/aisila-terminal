    function tossSection() {
        const s = tossState, has = (k) => !!(s && s.keys && s.keys[k]);
        const rows = TOSS_KEYS.map(([k, label, ph]) => `<div class="set-row"><label>${label} <small>${s ? (has(k) ? '들어가 있음 — 값은 다시 보여 주지 않습니다. 바꾸려면 새로 넣으세요' : '비어 있음') : s === false ? '' : '서버 상태를 읽는 중…'}</small></label><input type="password" class="set-input" id="toss-${k}" autocomplete="new-password" spellcheck="false" placeholder="${esc(ph)}"></div>`).join('');
        const tok = !s ? (s === false ? '서버를 다시 시작해야 이 칸이 동작합니다 (toss.py)' : '') : s.token.have ? `토큰 있음 · ${Math.round(s.token.left_sec / 60)}분 남음 · 받은 횟수 ${s.token.issued}` : s.token.fail ? `토큰 없음 — ${s.token.fail}` : (has('toss_client_id') && has('toss_client_secret') ? '토큰은 아직 안 받음 — 연결 시험을 누르세요' : '열쇠 두 개를 넣으세요');
        const lim = s && s.groups ? Object.entries(s.groups).map(([g, v]) => `${g} ${v.seen || v.doc}${v.seen ? '' : '(문서 값)'} → 초당 ${v.use_per_sec}${v.calls ? ` · ${v.calls}회` : ''}${v.hits429 ? ` · 429 ${v.hits429}번` : ''}${v.paused_sec ? ` · ${v.paused_sec}초 멈춤` : ''}`) : [];
        const kr = s && s.streams && s.streams.kr, uw = s && s.streams && s.streams.us, us = s && s.us, ago = (sec) => (sec == null ? '' : sec < 60 ? `${sec}초 전` : `${Math.round(sec / 60)}분 전`);
        const wsLine = (w) => `${w.state} · 종목 ${w.codes}개 (구독 ${w.subscribed}${w.rejected ? ` · 거부 ${w.rejected}` : ''}) · 받은 체결 ${w.trades}${w.last_trade_sec != null ? ` (마지막 ${ago(w.last_trade_sec)})` : ''}${w.error ? ` · 마지막 오류 ${w.error}` : ''}`;
        const md = s && s.usage && s.usage.MARKET_DATA != null ? Math.round(s.usage.MARKET_DATA * 100) : null;
        const lines = !(kr && us) ? [] : [`국내 실시간 체결 (시장 탭 국내 체결 테이프 ${Object.keys(TAPE_STOCKS_KR).length}종목, 차트·리서치 탭의 국내 종목, 남는 자리에 지도 탭 한국 지도 — 웹소켓 100종목까지, 호출 한도 안 씀): ${wsLine(kr)}`,
            `미국 (데이마켓엔 늘 · 프리·정규·애프터엔 Yahoo가 끊겼을 때만): ${us.mode}${us.day_windows.length ? ` · 데이마켓 ${us.day_windows.join(', ')}` : ''}`,
            `　웹소켓 ${uw.codes}종목: ${wsLine(uw)}`,
            `　나머지 현재가 조회: ${us.rest_syms}종목 · ${us.rest_every}초마다${us.polls ? ` · 바뀐 값 ${us.rows}` : ''}${us.missing ? ` · 토스에 없는 종목 ${us.missing}` : ''}${us.error ? ` · 마지막 오류 ${us.error}` : ''}`,
            `현재가 묶음 사용률 (최근 10초): ${md == null ? '-' : md + '%'} — 50% 넘으면 조회 간격을 두 배로`];
        return `<div class="set-sec" id="set-toss"><h3>토스증권 Open API <small>국내·미국 시세 (미국 데이마켓 포함) · 서버에 저장</small></h3>${rows}
            <div class="set-row"><label>${esc(tok)}</label><button type="button" class="chip" data-a="toss-save">넣기</button><button type="button" class="chip" data-a="toss-test">연결 시험</button><button type="button" class="chip" data-a="toss-clear">지우기</button></div>
            ${tossMsg ? `<div class="set-note toss-out">${esc(tossMsg).replace(/\n/g, '<br>')}</div>` : ''}
            ${lines.length ? `<div class="set-note toss-out">${lines.map(esc).join('<br>')}</div>` : ''}
            <div class="set-note">빈 칸은 그대로 둡니다. <b>허용 IP</b>: 토스증권 WTS 설정 &gt; Open API &gt; 허용 IP 관리에 NAS 공인 IP${s && s.public_ip ? ` <b>${esc(s.public_ip)}</b>` : ''}(PC와 같은 IP)를 등록해야 합니다. 토큰은 클라이언트당 1개라 같은 열쇠로 다른 프로그램이 토큰을 받으면 이쪽이 끊깁니다.
            ${lim.length ? `<br>호출 한도 (API 묶음마다 초당 · 응답 머리에 실제 값이 오면 그것을 따르고, 그 80% 빠르기로 고르게 부름):<br>${lim.map(esc).join('<br>')}` : ''}</div></div>`;
    }
