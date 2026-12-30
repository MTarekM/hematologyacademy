#!/usr/bin/env python3
"""Stop add-on scripts from renewing the sign-in themselves (Dec 30).
essays-end-*.js and admin-sealer-*.js each posted their own refresh_token grant to Supabase
with the stored refresh token and wrote the answer back into the stored session. The app's
own sign-in client renews the same token. Supabase rotates refresh tokens and treats a token
used again after its short reuse window as stolen, which ends the whole sign-in: the member
is asked to sign in again. essays-panel was changed the same way in z1090.
Now both only pick up a newer token that the app's client has stored, waiting up to 6 s.
Usage: python3 -I _dev/auth/no-token-refresh.py   (from the repo root; rewrites index.html)"""
import hashlib, re, sys, os

WAIT = '''(admin, slot, sess) {
    /* Dec 30: this script no longer renews the sign-in itself (essays-panel stopped in z1090).
       Its own refresh_token grant rotated the token behind the app's sign-in client, and
       Supabase ends a sign-in whose old token is used again, so members were signed out.
       It now waits up to 6 s for the newer token that the app's client stores. */
    var cur = __CUR__, tries = 0;
    return new Promise(function (res) {
      (function look() {
        var t = null;
        try {
          for (var i = 0; i < localStorage.length; i++) {
            var k = localStorage.key(i);
            if (k && k.indexOf('sb-') === 0 && k.indexOf('-auth-token') > 0) { var s = JSON.parse(localStorage.getItem(k) || 'null'); t = s && s.access_token; break; }
          }
        } catch (e) {}
        if (t && t !== cur) return res(t);
        if (++tries > 12) return res(null);
        setTimeout(look, 500);
      })();
    });
  }'''

def name_for(body, prefix):
    return prefix + '-' + hashlib.sha256(body.encode()).hexdigest()[:16] + '.js'

def patch(path, fn_sig_re, prefix, params, cur):
    s = open(path, encoding='utf-8').read()
    m = re.search(fn_sig_re, s)
    if not m:
        sys.exit('pattern not found in ' + path)
    start = m.start(1)
    # find the matching closing brace of the function body
    i = s.index('{', start); depth = 0
    for j in range(i, len(s)):
        if s[j] == '{': depth += 1
        elif s[j] == '}':
            depth -= 1
            if depth == 0: end = j + 1; break
    new = s[:start] + WAIT.replace('(admin, slot, sess) {', params + ' {', 1).replace('__CUR__', cur) + s[end:]
    head = new[:new.find('function refreshSessionOld')] if 'function refreshSessionOld' in new else new
    if "grant_type=refresh_token" in head: sys.exit('a refresh_token grant is still live in ' + path)
    out = name_for(new, prefix)
    open(out, 'w', encoding='utf-8').write(new)
    return out

html = open('index.html', encoding='utf-8').read()
old_end = re.search(r'essays-end-[0-9a-f]{16}\.js', html).group(0)
old_seal = re.search(r'admin-sealer-[0-9a-f]{16}\.js', html).group(0)
new_end = patch(old_end, r'function refreshSession(\(admin, slot, sess\) \{)', 'essays-end', '(admin, slot, sess)', 'sess && sess.access_token')
new_seal = patch(old_seal, r'function refresh(\(got\) \{)', 'admin-sealer', '(got)', 'got && got.s && got.s.access_token')
html = html.replace(old_end, new_end).replace(old_seal, new_seal)
open('index.html', 'w', encoding='utf-8').write(html)
print(old_end, '->', new_end)
print(old_seal, '->', new_seal)
