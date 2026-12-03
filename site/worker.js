// PlayMode site worker: serves the static site, and gives every watch link its own
// share preview (title, description, picture) so Facebook/WhatsApp/X cards show the actual video.
const esc = s => String(s ?? '');
export default {
  async fetch(req, env) {
    const url = new URL(req.url);
    if (url.pathname !== '/watch.html' && url.pathname !== '/watch') return env.ASSETS.fetch(req);
    const page = await env.ASSETS.fetch(new Request(new URL('/watch' + url.search, url.origin), req));
    const id = url.searchParams.get('v');
    if (!id || !page.ok) return page;
    let m = null;
    try {
      const st = await (await env.ASSETS.fetch(new Request(new URL('/station.json', url.origin)))).json();
      m = (st.library || []).find(x => x.id === id);
    } catch (e) {}
    if (!m) return page;
    const abs = u => /^https?:/.test(u) ? u : new URL(u, url.origin).href;
    const image = m.thumb ? abs(String(m.thumb).replace('/mqdefault.jpg', '/hqdefault.jpg')) : abs('/assets/ofala01.jpg');
    const title = `${m.title}${m.artist ? ' · ' + m.artist : ''}`;
    const desc = m.live ? `Live on PlayMode 24${m.airs ? ': ' + m.airs : ''}. WATCH NOW free on PlayMode TV.` : `▶ WATCH NOW on PlayMode TV${m.category ? ' · ' + m.category : ''}. Switch to your PlayMode.`;
    const set = v => ({ element(e) { e.setAttribute('content', esc(v)); } });
    return new HTMLRewriter()
      .on('title', { element(e) { e.setInnerContent(title + ' | PlayMode TV'); } })
      .on('meta[property="og:title"]', set(title))
      .on('meta[property="og:description"]', set(desc))
      .on('meta[name="description"]', set(desc))
      .on('meta[property="og:image"]', set(image))
      .on('meta[name="twitter:image"]', set(image))
      .on('head', { element(e) { e.append(`<meta property="og:url" content="${url.origin}/watch.html?v=${encodeURIComponent(id)}">`, { html: true }); } })
      .transform(new Response(page.body, page));
  }
};
