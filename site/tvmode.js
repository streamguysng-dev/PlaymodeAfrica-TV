/* PlayMode TV mode: full screen with the on-screen graphics kept on.
   Adds a broadcast overlay (logo bug, Lagos clock, scrolling ticker) to a player
   container and shows it whenever that container is full screen.
   Phones whose browser can only full-screen the bare video (iPhone) get a
   "pseudo full screen" that fills the screen with the same graphics. */
(function () {
  const CSS = `
.tvx .tv-ov{display:none}
.tvx.tv-on{border-radius:0!important;background:#000!important;border:0!important;box-shadow:none!important}
.tvx.tv-pseudo{position:fixed!important;inset:0!important;width:100vw!important;height:100vh!important;height:100dvh!important;z-index:2147483000!important;aspect-ratio:auto!important;margin:0!important}
.tvx.tv-on > video,.tvx.tv-on > iframe,.tvx.tv-on > .slate{position:absolute!important;left:0!important;top:0!important;width:100%!important;height:calc(100% - var(--tvh))!important;object-fit:contain!important;background:#000}
.tvx.tv-on .lower3{bottom:var(--tvh)!important}
.tvx.tv-on .tap{display:none!important}
.tvx.own-bug .tv-bug,.tvx.tv-on .close{display:none!important}
.tvx.tv-on .bug{top:clamp(10px,2.4vh,24px)!important;right:clamp(12px,2vw,28px)!important;width:clamp(74px,9vw,150px)!important;opacity:.88!important}
.tvx{--tvh:clamp(34px,6.2vh,56px)}
.tvx.tv-on .tv-ov{display:block;position:absolute;inset:0;pointer-events:none;z-index:6;font-family:inherit}
.tv-bug{position:absolute;top:clamp(10px,2.4vh,24px);right:clamp(12px,2vw,28px);width:clamp(74px,9vw,150px);opacity:.88;filter:drop-shadow(0 2px 6px rgba(0,0,0,.6))}
.tv-strip{position:absolute;left:0;right:0;bottom:0;height:var(--tvh);display:flex;align-items:stretch;background:#9E0B12;border-top:2px solid #E3141C;overflow:hidden;color:#fff}
.tv-clock{flex:none;display:flex;align-items:center;gap:6px;padding:0 clamp(10px,1.4vw,20px);background:#000;font-weight:800;font-size:calc(var(--tvh) * .42);letter-spacing:.02em;font-variant-numeric:tabular-nums}
.tv-clock small{font-size:.62em;color:#FF7A1A;font-weight:800}
.tv-lbl{flex:none;display:flex;align-items:center;padding:0 clamp(10px,1.2vw,18px);background:#E3141C;font-weight:900;font-size:calc(var(--tvh) * .34);letter-spacing:.06em;position:relative}
.tv-crawl{flex:1;overflow:hidden;display:flex;align-items:center}
.tv-track{flex:none;display:flex;white-space:nowrap;animation:tvcrawl 60s linear infinite;will-change:transform}
.tv-track span{flex:none;padding:0 2.2em;font-weight:600;font-size:calc(var(--tvh) * .40)}
.tv-track span b{color:#FF7A1A;margin-right:.6em}
@keyframes tvcrawl{from{transform:translateX(0)}to{transform:translateX(-50%)}}
.tv-exit{position:absolute;top:clamp(10px,2.4vh,24px);left:clamp(12px,2vw,28px);width:44px;height:44px;border-radius:50%;border:0;background:rgba(0,0,0,.6);display:grid;place-items:center;pointer-events:auto;cursor:pointer}
.tv-hint{position:absolute;left:50%;top:40%;transform:translate(-50%,-50%);background:rgba(0,0,0,.78);color:#fff;font-weight:700;font-size:15px;padding:10px 16px;border-radius:999px;white-space:nowrap;opacity:0;transition:opacity .4s}
@media (orientation:portrait){.tvx.tv-pseudo .tv-hint.show{opacity:1}}
@media (prefers-reduced-motion:reduce){.tv-track{animation:none}}
body.tv-lock{overflow:hidden}`;
  let styled = false;
  const esc = s => String(s ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
  const clockFmt = new Intl.DateTimeFormat('en-GB', {timeZone: 'Africa/Lagos', hour: '2-digit', minute: '2-digit', hour12: false});

  function attach(el, opt) {
    opt = Object.assign({bug: true, exit: false, label: 'PLAYMODE 24', logo: 'assets/logo.png', onChange: null}, opt || {});
    if (!styled) { const s = document.createElement('style'); s.textContent = CSS; document.head.appendChild(s); styled = true; }
    el.classList.add('tvx');
    const ov = document.createElement('div');
    ov.className = 'tv-ov';
    ov.innerHTML = (opt.bug ? `<img class="tv-bug" src="${esc(opt.logo)}" alt="">` : '') +
      (opt.exit ? `<button class="tv-exit" type="button" aria-label="Exit full screen"><svg width="16" height="16" viewBox="0 0 14 14"><path d="M1 1l12 12M13 1L1 13" stroke="#fff" stroke-width="2"/></svg></button>` : '') +
      `<div class="tv-hint">Turn your phone sideways</div>` +
      `<div class="tv-strip"><div class="tv-clock"><span class="t">--:--</span><small>WAT</small></div><div class="tv-lbl">${esc(opt.label)}</div><div class="tv-crawl"><div class="tv-track"></div></div></div>`;
    el.appendChild(ov);
    const clock = ov.querySelector('.tv-clock .t'), track = ov.querySelector('.tv-track'), hint = ov.querySelector('.tv-hint');
    let pseudo = false, timer = null;

    const tickClock = () => { clock.textContent = clockFmt.format(new Date()); };
    const fsEl = () => document.fullscreenElement || document.webkitFullscreenElement || null;
    const isOn = () => el.classList.contains('tv-on');
    function sync() {
      const on = pseudo || fsEl() === el;
      el.classList.toggle('tv-on', on);
      el.classList.toggle('tv-pseudo', pseudo);
      document.body.classList.toggle('tv-lock', pseudo);
      clearInterval(timer);
      if (on) { tickClock(); timer = setInterval(tickClock, 1000); }
      if (opt.onChange) opt.onChange(on);
    }
    document.addEventListener('fullscreenchange', sync);
    document.addEventListener('webkitfullscreenchange', sync);

    function enter() {
      const req = el.requestFullscreen || el.webkitRequestFullscreen;
      const goPseudo = () => {
        pseudo = true; sync();
        hint.classList.add('show'); setTimeout(() => hint.classList.remove('show'), 3500);
      };
      if (!req) return goPseudo();
      try {
        const p = req.call(el);
        if (p && p.then) p.then(() => { try { screen.orientation.lock('landscape').catch(() => {}); } catch (e) {} }).catch(goPseudo);
      } catch (e) { goPseudo(); }
    }
    function exit() {
      if (pseudo) { pseudo = false; sync(); return; }
      if (fsEl()) (document.exitFullscreen || document.webkitExitFullscreen).call(document);
    }
    function setTicker(items) {
      const list = (items || []).filter(Boolean);
      const one = list.map(t => `<span><b>PLAYMODE</b>${esc(t)}</span>`).join('');
      track.innerHTML = one + one;
      const chars = list.join('').length + list.length * 14;
      track.style.animationDuration = Math.max(25, Math.round(chars * 0.22)) + 's';
    }
    const ex = ov.querySelector('.tv-exit');
    if (ex) ex.addEventListener('click', exit);
    document.addEventListener('keydown', e => { if (e.key === 'Escape' && pseudo) exit(); });
    return {enter, exit, toggle: () => (isOn() ? exit() : enter()), setTicker, isOn};
  }
  window.TVMode = {attach};
})();
