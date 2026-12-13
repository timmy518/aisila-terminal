        // 터미널과 같은 테마를 쓴다 (터미널이 localStorage의 theme에 저장). 그리기 전에 적용해 깜빡임을 막는다
        (function () {
            var root = document.documentElement;
            if (window.self !== window.top) root.classList.add('embedded');
            var apply = function () { try { root.dataset.theme = localStorage.getItem('theme') || 'amber'; } catch (e) {} };
            apply();
            window.addEventListener('storage', function (ev) { if (ev.key === 'theme') apply(); });  // 터미널에서 테마를 바꾸면 따라간다
        })();
