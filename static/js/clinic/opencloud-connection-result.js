(() => {
    const done = document.querySelector('[data-connected]').dataset.connected === 'yes';
    const account = document.querySelector('main a').href;
    function finish() {
        if (window.opener) window.close();
        if (!window.closed) window.location.replace(account);
    }
    document.getElementById('connection-close').addEventListener('click', finish);
    if (done) {
        if (window.opener) {
            window.opener.postMessage({type: 'ploudrli-opencloud-connected'}, location.origin);
        }
        finish();
    }
})();
