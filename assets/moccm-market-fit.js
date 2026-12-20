(() => {
  const frames = Array.from(document.querySelectorAll('.moccm-market-fix iframe[data-moccm-fit]'));
  if (!frames.length) return;
  window.addEventListener('message', event => {
    const frame = frames.find(f => f.contentWindow === event.source);
    const data = event.data;
    if (!frame || !data || data.type !== 'moccm-market-height' || typeof data.height !== 'number' || !Number.isFinite(data.height)) return;
    frame.style.setProperty('--moccm-frame-height', Math.max(125, Math.min(1200, Math.ceil(data.height) + 8)) + 'px');
  });
  function request(frame) { if (frame.contentWindow) frame.contentWindow.postMessage({type:'moccm-market-measure'}, '*'); }
  frames.forEach(frame => {frame.addEventListener('load', () => request(frame));request(frame);});
})();
