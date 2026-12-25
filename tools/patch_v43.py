# v43: a token refresh that can never send an outdated token; a diagnosis line in the menu.
import io, sys
def rd(p): return io.open(p, encoding='utf-8', newline='').read()
def wr(p, s): io.open(p, 'w', encoding='utf-8', newline='').write(s)
def sub(p, old, new):
    s = rd(p)
    if s.count(old) != 1: sys.exit('ANCHOR %r: %d x in %s' % (old[:50], s.count(old), p))
    wr(p, s.replace(old, new)); print('ok', p, old[:40].replace('\n', ' '))
P = 'index.html'
sub(P, '<div id="syncBox"></div>', '<div id="syncBox"></div>\n    <div class="hint" id="diagLine"></div>')
sub(P, "const SESSION_KEY = 'stillzeit.session'", "const SESSION_KEY = 'stillzeit.session', SINCE_KEY = 'stillzeit.since', AUTHEND_KEY = 'stillzeit.authEnd'")
sub(P, """  async function ensureSession() {
    if (!SYNC || !session) return false;
    if (Date.now() / 1000 < session.expires_at - 60) return true;
    try {
      const r = await fetch(SYNC.url + '/auth/v1/token?grant_type=refresh_token', {
        method: 'POST', headers: { apikey: SYNC.key, 'Content-Type': 'application/json' },
        body: JSON.stringify({ refresh_token: session.refresh_token })
      });
      if (!r.ok) {
        let stored = null;
        try { stored = JSON.parse(localStorage.getItem(SESSION_KEY) || 'null'); } catch (err) { stored = null; }
        if (stored && stored.access_token !== session.access_token) { session = stored; return Date.now() / 1000 < session.expires_at - 60; }
        // 400/401: the refresh token is gone for good. Anything else (server busy, 5xx) is tried again later.
        if (r.status === 400 || r.status === 401) { authExpired = true; setSyncState('error', 'Anmeldung abgelaufen. Unten neu anmelden, die Familie bleibt.'); }
        else setSyncState('error', 'Server antwortet gerade nicht (' + r.status + '). Versucht es gleich nochmal.');
        return false;
      }
      adoptSession(await r.json());
      authExpired = false; reloginMsg = '';
      return true;
    } catch (e) { return false; }
  }
""", """  const storedSession = () => { try { return JSON.parse(localStorage.getItem(SESSION_KEY) || 'null'); } catch (err) { return null; } };
  const sessionFresh = () => !!session && Date.now() / 1000 < session.expires_at - 60;
  // A refresh token works once. A window of this app (a tab left open, the installed app) that still holds an
  // older one and sends it makes the server end the sign-in for every window. So: one refresh at a time across
  // all windows of this browser, and each one first takes over what another window has stored meanwhile.
  const refreshLock = fn => (navigator.locks && navigator.locks.request) ? navigator.locks.request('stillzeit-refresh', fn) : fn();
  function noteAuthEnd(status, why) {
    try {
      const tag = String(session.refresh_token || '').slice(-6), old = JSON.parse(localStorage.getItem(AUTHEND_KEY) || 'null');
      if (!old || old.tag !== tag) localStorage.setItem(AUTHEND_KEY, JSON.stringify({ at: Date.now(), why: (status + ' ' + why).trim().slice(0, 90), tag }));
    } catch (err) {}
    renderDiag();
  }
  async function ensureSession() {
    if (!SYNC || !session) return false;
    if (sessionFresh()) return true;
    return refreshLock(async () => {
      const st = storedSession();
      if (st && st.refresh_token && session && st.access_token !== session.access_token) session = st;      // another window has refreshed meanwhile: its tokens are the current ones
      if (!session) return false;
      if (sessionFresh()) return true;
      try {
        const r = await fetch(SYNC.url + '/auth/v1/token?grant_type=refresh_token', {
          method: 'POST', headers: { apikey: SYNC.key, 'Content-Type': 'application/json' },
          body: JSON.stringify({ refresh_token: session.refresh_token })
        });
        if (!r.ok) {
          let why = '';
          try { const j = await r.json(); why = String(j.error_code || j.error_description || j.msg || j.error || ''); } catch (err) {}
          const stored = storedSession();
          if (stored && stored.access_token !== session.access_token) { session = stored; return sessionFresh(); }
          // 400/401: the refresh token is gone for good. Anything else (server busy, 5xx) is tried again later.
          if (r.status === 400 || r.status === 401) { authExpired = true; noteAuthEnd(r.status, why); setSyncState('error', 'Anmeldung abgelaufen. Unten neu anmelden, die Familie bleibt.'); }
          else setSyncState('error', 'Server antwortet gerade nicht (' + r.status + '). Versucht es gleich nochmal.');
          return false;
        }
        adoptSession(await r.json());
        authExpired = false; reloginMsg = '';
        return true;
      } catch (e) { return false; }
    });
  }
  // What this browser's storage can tell about itself, for the day the sync is gone again: since when the
  // storage exists (a date of today on a long-used phone means it was emptied), whether the browser protects
  // it against automatic clearing, and when and why the server last ended the sign-in.
  let diagKept = null;
  function renderDiag() {
    const el = $('diagLine'); if (!el) return;
    const dt = t => new Date(t).toLocaleString('de-DE', { day: 'numeric', month: 'numeric', year: '2-digit', hour: '2-digit', minute: '2-digit' });
    let since = null, end = null;
    try { since = JSON.parse(localStorage.getItem(SINCE_KEY) || 'null'); } catch (e) {}
    try { end = JSON.parse(localStorage.getItem(AUTHEND_KEY) || 'null'); } catch (e) {}
    const parts = [];
    if (since && since.at) parts.push('Speicher dieses Browsers: ' + (since.had ? 'mindestens seit ' : 'neu angelegt am ') + dt(since.at));
    if (diagKept != null) parts.push(diagKept ? 'vor automatischem Leeren geschützt' : 'nicht vor automatischem Leeren geschützt');
    if (end && end.at) parts.push('letzte Abmeldung durch den Server: ' + dt(end.at) + ' (' + end.why + ')');
    el.textContent = parts.join(' · ');
  }
""")
sub(P, "  function renderSyncBox() {\n    const box = $('syncBox');\n", "  function renderSyncBox() {\n    const box = $('syncBox');\n    renderDiag();\n")
sub(P, "  load();\n  if (navigator.storage && navigator.storage.persist) navigator.storage.persist();\n",
"""  try { if (!localStorage.getItem(SINCE_KEY)) localStorage.setItem(SINCE_KEY, JSON.stringify({ at: Date.now(), had: !!(localStorage.getItem(DB_KEY) || localStorage.getItem(SESSION_KEY)) })); } catch (e) {}      // before anything else writes: was there something already?
  load();
  if (navigator.storage && navigator.storage.persist) navigator.storage.persist().then(ok => { diagKept = !!ok; renderDiag(); }, () => {});
""")
sub(P, "Stillzeit · v42</div>", "Stillzeit · v43</div>")
sub('sw.js', "const CACHE = 'stillzeit-v42';", "const CACHE = 'stillzeit-v43';")
