// Report activity only when a recording is running or bytes are being sent.
export function mediaActivity(onExpired) {
    let nextAt = 0;
    return () => {
        const now = performance.now();
        if (now < nextAt) return;
        nextAt = now + 30_000;
        void fetch('/api/user/media-activity', {
            method: 'POST', credentials: 'same-origin', cache: 'no-store',
            headers: { Accept: 'application/json' },
        }).then((response) => {
            if (response.status === 401) onExpired?.();
        }).catch(() => {}); // Capture or upload can still continue after a transient failure.
    };
}
