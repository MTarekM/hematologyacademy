package org.hematologyacademy.app;

import android.content.Context;
import android.net.ConnectivityManager;
import android.net.NetworkInfo;
import android.net.Uri;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;

import java.io.ByteArrayInputStream;
import java.io.ByteArrayOutputStream;
import java.io.File;
import java.io.FileInputStream;
import java.io.FileOutputStream;
import java.io.InputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.util.HashMap;
import java.util.Locale;
import java.util.Map;
import java.util.regex.Pattern;

/**
 * The app's own copy of the site, kept in the app's private storage (getFilesDir()), which the
 * browser, Chrome's "clear cache" and phone cleaner apps do not touch. Only "Clear storage" or
 * uninstalling the app removes it.
 *
 * Every same-site GET that the page or its service worker makes passes through here. Files named
 * by their hash (parts, assets, atlas pictures) are answered from the copy first; everything else
 * goes to the network first and falls back to the copy when the network fails. Every 200 answer
 * from the network is kept. Sealed files stay sealed: they are kept exactly as served.
 */
final class Store {
    static final String HOST = "mtarekm.github.io";
    static final String ROOT = "/hematologyacademy/";
    private static final Pattern HASHED = Pattern.compile(".*-[0-9a-f]{16}\\.(js|json|css)$");
    private static final Pattern MEDIA = Pattern.compile(".*\\.(mp4|webm|mp3|m4a|ogg)$", Pattern.CASE_INSENSITIVE);

    private final Context ctx;
    private final File base;

    Store(Context ctx) {
        this.ctx = ctx.getApplicationContext();
        this.base = new File(this.ctx.getFilesDir(), "site");
        //noinspection ResultOfMethodCallIgnored
        base.mkdirs();
    }

    static boolean ours(Uri u) {
        return u != null && "https".equals(u.getScheme()) && HOST.equalsIgnoreCase(u.getHost())
                && u.getPath() != null && (u.getPath() + "/").startsWith(ROOT);
    }

    private static String rel(Uri u) {
        String p = u.getPath();
        if (p == null) return null;
        if ((p + "/").equals(ROOT)) return "index.html";
        String r = p.substring(ROOT.length());
        if (r.isEmpty() || r.endsWith("/")) r = r + "index.html";
        for (String seg : r.split("/")) if (seg.equals("..") || seg.equals(".")) return null;
        return r;
    }

    private static boolean immutable(String rel) {
        return rel.endsWith(".bin") || rel.startsWith("assets/") || rel.startsWith("atlas/") || HASHED.matcher(rel).matches();
    }

    private boolean online() {
        try {
            ConnectivityManager cm = (ConnectivityManager) ctx.getSystemService(Context.CONNECTIVITY_SERVICE);
            NetworkInfo n = cm == null ? null : cm.getActiveNetworkInfo();
            return n != null && n.isConnected();
        } catch (Exception e) {
            return true;
        }
    }

    WebResourceResponse handle(WebResourceRequest req) {
        try {
            if (!"GET".equalsIgnoreCase(req.getMethod())) return null;
            Uri u = req.getUrl();
            if (!ours(u)) return null;
            Map<String, String> h = req.getRequestHeaders();
            if (h != null) for (String k : h.keySet()) if ("range".equalsIgnoreCase(k)) return null;
            String rel = rel(u);
            if (rel == null || MEDIA.matcher(rel).matches()) return null;
            boolean noCache = false;
            if (h != null) for (Map.Entry<String, String> e : h.entrySet()) {
                String k = e.getKey().toLowerCase(Locale.ROOT), v = String.valueOf(e.getValue()).toLowerCase(Locale.ROOT);
                if ((k.equals("cache-control") || k.equals("pragma")) && v.contains("no-cache")) noCache = true;
            }
            if (immutable(rel) && !noCache) {
                WebResourceResponse hit = stored(rel);
                if (hit != null) return hit;
            }
            if (!online()) return stored(rel);
            try {
                return network(u, h, rel);
            } catch (Exception netFail) {
                return stored(rel);
            }
        } catch (Exception e) {
            return null;
        }
    }

    private WebResourceResponse network(Uri u, Map<String, String> h, String rel) throws Exception {
        HttpURLConnection c = (HttpURLConnection) new URL(u.toString()).openConnection();
        c.setConnectTimeout(8000);
        c.setReadTimeout(30000);
        c.setUseCaches(false);
        if (h != null) for (Map.Entry<String, String> e : h.entrySet()) {
            String k = e.getKey().toLowerCase(Locale.ROOT);
            if (k.equals("accept-encoding") || k.equals("range") || k.equals("if-none-match") || k.equals("if-modified-since") || k.equals("host") || k.equals("connection")) continue;
            c.setRequestProperty(e.getKey(), e.getValue());
        }
        int code = c.getResponseCode();
        if (code >= 300 && code < 400) { c.disconnect(); return null; }
        InputStream in = code >= 400 ? c.getErrorStream() : c.getInputStream();
        byte[] body = read(in);
        String ct = c.getContentType();
        String mime = mimeOf(ct, rel), enc = charsetOf(ct);
        c.disconnect();
        if (code == 200) keep(rel, body, ct == null ? mime : ct);
        else if (code >= 500) {
            WebResourceResponse hit = stored(rel);
            if (hit != null) return hit;
        }
        Map<String, String> out = new HashMap<>();
        out.put("Cache-Control", "no-store");
        return new WebResourceResponse(mime, enc, code, reason(code), out, new ByteArrayInputStream(body == null ? new byte[0] : body));
    }

    private WebResourceResponse stored(String rel) {
        File f = new File(base, rel);
        if (!f.isFile()) return null;
        try {
            String ct = null;
            File t = new File(base, rel + ".ct");
            if (t.isFile()) ct = new String(read(new FileInputStream(t)), StandardCharsets.UTF_8).trim();
            Map<String, String> out = new HashMap<>();
            out.put("Cache-Control", "no-store");
            return new WebResourceResponse(mimeOf(ct, rel), charsetOf(ct), 200, "OK", out, new FileInputStream(f));
        } catch (Exception e) {
            return null;
        }
    }

    private void keep(String rel, byte[] body, String ct) {
        if (body == null) return;
        try {
            File f = new File(base, rel);
            File dir = f.getParentFile();
            if (dir != null) //noinspection ResultOfMethodCallIgnored
                dir.mkdirs();
            File tmp = new File(base, rel + ".tmp");
            try (FileOutputStream o = new FileOutputStream(tmp)) { o.write(body); }
            if (!tmp.renameTo(f)) { f.delete(); tmp.renameTo(f); }
            try (FileOutputStream o = new FileOutputStream(new File(base, rel + ".ct"))) { o.write(ct.getBytes(StandardCharsets.UTF_8)); }
        } catch (Exception ignored) {
        }
    }

    private static byte[] read(InputStream in) throws Exception {
        if (in == null) return new byte[0];
        try (InputStream i = in) {
            ByteArrayOutputStream b = new ByteArrayOutputStream();
            byte[] buf = new byte[65536];
            int n;
            while ((n = i.read(buf)) > 0) b.write(buf, 0, n);
            return b.toByteArray();
        }
    }

    private static String mimeOf(String ct, String rel) {
        if (ct != null && !ct.isEmpty()) {
            String m = ct.split(";")[0].trim();
            if (!m.isEmpty()) return m;
        }
        String r = rel.toLowerCase(Locale.ROOT);
        if (r.endsWith(".html")) return "text/html";
        if (r.endsWith(".js") || r.endsWith(".mjs")) return "text/javascript";
        if (r.endsWith(".json") || r.endsWith(".webmanifest")) return "application/json";
        if (r.endsWith(".css")) return "text/css";
        if (r.endsWith(".png")) return "image/png";
        if (r.endsWith(".jpg") || r.endsWith(".jpeg")) return "image/jpeg";
        if (r.endsWith(".webp")) return "image/webp";
        if (r.endsWith(".avif")) return "image/avif";
        if (r.endsWith(".svg")) return "image/svg+xml";
        if (r.endsWith(".ico")) return "image/x-icon";
        return "application/octet-stream";
    }

    private static String charsetOf(String ct) {
        if (ct != null) for (String part : ct.split(";")) {
            String p = part.trim();
            if (p.toLowerCase(Locale.ROOT).startsWith("charset=")) return p.substring(8).trim();
        }
        return null;
    }

    private static String reason(int code) {
        switch (code) {
            case 200: return "OK";
            case 301: return "Moved Permanently";
            case 302: return "Found";
            case 304: return "Not Modified";
            case 404: return "Not Found";
            default: return "Status " + code;
        }
    }
}
