package org.hematologyacademy.app;

import android.app.Activity;
import android.content.ActivityNotFoundException;
import android.content.ContentValues;
import android.content.Intent;
import android.net.Uri;
import android.os.Build;
import android.os.Bundle;
import android.os.Environment;
import android.provider.MediaStore;
import android.speech.tts.TextToSpeech;
import android.speech.tts.UtteranceProgressListener;
import android.util.Base64;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.JavascriptInterface;
import android.webkit.ServiceWorkerClient;
import android.webkit.ServiceWorkerController;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.FrameLayout;
import android.widget.Toast;

import java.io.File;
import java.io.FileOutputStream;
import java.io.OutputStream;
import java.util.Locale;

public class MainActivity extends Activity {
    static final String SITE = "https://" + Store.HOST + Store.ROOT;
    // Sign-in happens in the phone's browser, because Google does not allow it inside an app's
    // web view. The browser page hands the sign-in back to the app (see app-signin.html).
    private static final String AUTH_HOST = "oupmgywuothwjnfjgvut.supabase.co";
    private static final int PICK = 41;

    private WebView web;
    private Store store;
    private FrameLayout root;
    private View fullView;
    private WebChromeClient.CustomViewCallback fullCb;
    private ValueCallback<Uri[]> pickCb;
    private WebChromeClient chrome;
    private TextToSpeech tts;
    private boolean ttsReady;
    private String[] ttsPending;

    private static final String DL_JS =
            "(function(){if(window.__haAppDl||!window.HAApp)return;window.__haAppDl=1;" +
            "var oc=HTMLAnchorElement.prototype.click;" +
            "HTMLAnchorElement.prototype.click=function(){var h=this.href||'';" +
            "if(this.download&&/^(blob|data):/.test(h)){var n=this.download;" +
            "fetch(h).then(function(r){return r.blob()}).then(function(b){var fr=new FileReader();" +
            "fr.onload=function(){var s=String(fr.result);HAApp.saveFile(n,b.type||'application/octet-stream',s.slice(s.indexOf(',')+1))};" +
            "fr.readAsDataURL(b)}).catch(function(){});return}return oc.apply(this,arguments)};})();";

    @Override
    protected void onCreate(Bundle saved) {
        super.onCreate(saved);
        store = new Store(this);
        root = new FrameLayout(this);
        web = new WebView(this);
        root.addView(web, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
        setContentView(root);

        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setDatabaseEnabled(true);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setMediaPlaybackRequiresUserGesture(true);
        s.setUserAgentString(s.getUserAgentString() + " HAApp/1");
        web.addJavascriptInterface(new Bridge(), "HAApp");

        if (Build.VERSION.SDK_INT >= 24) {
            ServiceWorkerController.getInstance().setServiceWorkerClient(new ServiceWorkerClient() {
                @Override
                public WebResourceResponse shouldInterceptRequest(WebResourceRequest request) {
                    return store.handle(request);
                }
            });
        }

        web.setWebViewClient(new WebViewClient() {
            @Override
            public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest request) {
                return store.handle(request);
            }

            @Override
            public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                Uri u = request.getUrl();
                if (Store.ours(u) && u.getPath() != null && u.getPath().endsWith(".apk")) { openInChrome(u); return true; }
                // Google Drive connects in Chrome (Google's popup doesn't work inside an app) and comes back as hematologyacademy://drive.
                if (Store.ours(u) && u.getPath() != null && u.getPath().endsWith("app-drive.html")) { openInChrome(u); return true; }
                if (Store.ours(u)) return false;
                String scheme = u.getScheme() == null ? "" : u.getScheme();
                if (("https".equals(scheme)) && AUTH_HOST.equals(u.getHost()) && u.getPath() != null && u.getPath().startsWith("/auth/v1/authorize")) {
                    openInChrome(Uri.parse(SITE + "app-signin.html?go=" + Uri.encode(u.toString())));
                    return true;
                }
                if ("about".equals(scheme) || "blob".equals(scheme) || "data".equals(scheme)) return false;
                openOutside(u);
                return true;
            }

            @Override
            public void onPageFinished(WebView view, String url) {
                view.evaluateJavascript(DL_JS, null);
                if (pendingAuth != null && Store.ours(Uri.parse(url))) injectAuth();
                if (pendingDrive != null && Store.ours(Uri.parse(url))) injectDrive();
            }
        });

        chrome = new WebChromeClient() {
            @Override
            public void onShowCustomView(View view, CustomViewCallback cb) {
                if (fullView != null) { cb.onCustomViewHidden(); return; }
                fullView = view;
                fullCb = cb;
                root.addView(view, new FrameLayout.LayoutParams(ViewGroup.LayoutParams.MATCH_PARENT, ViewGroup.LayoutParams.MATCH_PARENT));
                web.setVisibility(View.GONE);
            }

            @Override
            public void onHideCustomView() {
                if (fullView == null) return;
                root.removeView(fullView);
                fullView = null;
                web.setVisibility(View.VISIBLE);
                if (fullCb != null) fullCb.onCustomViewHidden();
                fullCb = null;
            }

            @Override
            public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> cb, FileChooserParams params) {
                if (pickCb != null) pickCb.onReceiveValue(null);
                pickCb = cb;
                try {
                    startActivityForResult(params.createIntent(), PICK);
                } catch (ActivityNotFoundException e) {
                    pickCb = null;
                    return false;
                }
                return true;
            }
        };
        web.setWebChromeClient(chrome);

        if (!signInReturn(getIntent())) {
            if (saved != null) web.restoreState(saved);
            else web.loadUrl(SITE);
        }
    }

    // The browser page app-signin.html sends the sign-in back as hematologyacademy://auth/?t=<fragment>.
    // The fragment is handed to the site as it would arrive from the sign-in service, and the site's
    // own sign-in code reads it.
    private boolean signInReturn(Intent intent) {
        Uri d = intent == null ? null : intent.getData();
        if (d != null && "hematologyacademy".equals(d.getScheme()) && "drive".equals(d.getHost())) return driveReturn(d);
        if (d == null || !"hematologyacademy".equals(d.getScheme()) || !"auth".equals(d.getHost())) return false;
        String t = d.getEncodedFragment();
        if (t == null || !t.contains("access_token=")) t = d.getQueryParameter("t");
        if (t == null || !t.contains("access_token=")) return false;
        if (t.startsWith("#")) t = t.substring(1);
        // Hand the sign-in to the site by saving it where the site's own sign-in code keeps it, then
        // reloading. (Loading the site with the sign-in in its address did not work: when the page
        // was already open, only the address changed and the page never read it.)
        pendingAuth = t;
        String cur = web.getUrl();
        if (cur != null && Store.ours(Uri.parse(cur))) injectAuth();
        else web.loadUrl(SITE);
        return true;
    }

    private String pendingAuth, pendingDrive;

    // app-drive.html sends the Google Drive token back as hematologyacademy://drive#access_token=...&expires_in=...
    // It is kept in the site's local storage for the site's Drive code to use, then the page reloads and its Drive code picks it up.
    private boolean driveReturn(Uri d) {
        String t = d.getEncodedFragment();
        if (t == null || !t.contains("access_token=")) return false;
        pendingDrive = t;
        String cur = web.getUrl();
        if (cur != null && Store.ours(Uri.parse(cur))) injectDrive();
        else web.loadUrl(SITE);
        return true;
    }

    private void injectDrive() {
        final String t = pendingDrive;
        if (t == null) return;
        pendingDrive = null;
        String js = "(function(f){try{var p=new URLSearchParams(f),at=p.get('access_token'),ei=+p.get('expires_in')||3600;" +
                "if(!at)return'missing';localStorage.setItem('qb-drive-tok2',JSON.stringify({t:at,e:Date.now()+ei*1000}));" +
                "localStorage.setItem('qb-drive-dev','1');setTimeout(function(){location.reload()},50);return'ok'}catch(e){return'error '+e}})(" +
                org.json.JSONObject.quote(t) + ")";
        web.evaluateJavascript(js, r -> {
            if (r == null || !r.contains("ok")) Toast.makeText(MainActivity.this, "Google Drive could not be connected in the app. Tap Reconnect Google Drive again.", Toast.LENGTH_LONG).show();
        });
    }

    private void injectAuth() {
        final String t = pendingAuth;
        if (t == null) return;
        pendingAuth = null;
        String js = "(function(f){try{var p=new URLSearchParams(f),at=p.get('access_token'),rt=p.get('refresh_token');" +
                "if(!at||!rt)return'missing';var b=at.split('.')[1].replace(/-/g,'+').replace(/_/g,'/');" +
                "var c=JSON.parse(decodeURIComponent(escape(atob(b))));" +
                "var ei=+p.get('expires_in')||3600,ea=+p.get('expires_at')||c.exp||Math.floor(Date.now()/1000)+ei;" +
                "var s={access_token:at,token_type:p.get('token_type')||'bearer',expires_in:ei,expires_at:ea,refresh_token:rt," +
                "user:{id:c.sub,aud:c.aud,role:c.role,email:c.email,phone:c.phone||'',app_metadata:c.app_metadata||{},user_metadata:c.user_metadata||{}}};" +
                "localStorage.setItem('sb-oupmgywuothwjnfjgvut-auth-token',JSON.stringify(s));" +
                "try{localStorage.removeItem('qb-signedout');localStorage.setItem('qb-opened','1')}catch(e){}" +
                "setTimeout(function(){location.replace(location.pathname)},50);return'ok'}catch(e){return'error '+e}})(" +
                org.json.JSONObject.quote(t) + ")";
        web.evaluateJavascript(js, r -> {
            if (r == null || !r.contains("ok")) Toast.makeText(MainActivity.this, "Sign-in could not be saved in the app. Press Sign in again.", Toast.LENGTH_LONG).show();
        });
    }

    @Override
    protected void onNewIntent(Intent intent) {
        super.onNewIntent(intent);
        setIntent(intent);
        signInReturn(intent);
    }

    // Sign-in opens in Chrome itself where possible, so an installed copy of the website does
    // not take over the page.
    private void openInChrome(Uri u) {
        try {
            Intent i = new Intent(Intent.ACTION_VIEW, u);
            i.addCategory(Intent.CATEGORY_BROWSABLE);
            i.setPackage("com.android.chrome");
            startActivity(i);
        } catch (Exception e) {
            openOutside(u);
        }
    }

    private void openOutside(Uri u) {
        try {
            Intent i = new Intent(Intent.ACTION_VIEW, u);
            i.addCategory(Intent.CATEGORY_BROWSABLE);
            startActivity(i);
        } catch (Exception e) {
            Toast.makeText(this, "No app on this phone can open that link.", Toast.LENGTH_SHORT).show();
        }
    }

    @Override
    protected void onActivityResult(int req, int res, Intent data) {
        if (req == PICK && pickCb != null) {
            pickCb.onReceiveValue(WebChromeClient.FileChooserParams.parseResult(res, data));
            pickCb = null;
            return;
        }
        super.onActivityResult(req, res, data);
    }

    @Override
    protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        web.saveState(out);
    }

    /** Read-aloud for the Clinical examination and High-yield notes pages (WebView has no speechSynthesis). */
    private void ttsSay(String id, String text, float rate) {
        if (!ttsReady) { ttsPending = new String[]{id, text, String.valueOf(rate)}; return; }
        tts.setSpeechRate(rate <= 0 ? 1f : rate);
        tts.speak(text, TextToSpeech.QUEUE_FLUSH, null, id);
    }

    private void ttsDone(String id) {
        final String safe = id == null ? "" : id.replaceAll("[^A-Za-z0-9_-]", "");
        runOnUiThread(() -> web.evaluateJavascript("window.__haTtsDone&&window.__haTtsDone('" + safe + "')", null));
    }

    private void ttsStart() {
        if (tts != null) return;
        tts = new TextToSpeech(this, status -> {
            if (status != TextToSpeech.SUCCESS) { tts = null; return; }
            int r = tts.setLanguage(Locale.UK);
            if (r == TextToSpeech.LANG_MISSING_DATA || r == TextToSpeech.LANG_NOT_SUPPORTED) tts.setLanguage(Locale.US);
            tts.setOnUtteranceProgressListener(new UtteranceProgressListener() {
                @Override public void onStart(String id) { }
                @Override public void onDone(String id) { ttsDone(id); }
                @Override public void onError(String id) { ttsDone(id); }
            });
            ttsReady = true;
            if (ttsPending != null) { String[] p = ttsPending; ttsPending = null; ttsSay(p[0], p[1], Float.parseFloat(p[2])); }
        });
    }

    @Override
    protected void onDestroy() {
        if (tts != null) { tts.stop(); tts.shutdown(); tts = null; }
        super.onDestroy();
    }

    @Override
    public void onBackPressed() {
        if (fullView != null) { chrome.onHideCustomView(); return; }
        if (web.canGoBack()) web.goBack();
        else super.onBackPressed();
    }

    /** Lets the page save a lecture download or guideline into the phone's Downloads. */
    private final class Bridge {
        @JavascriptInterface
        public void saveFile(String name, String mime, String b64) {
            final String safe = (name == null || name.isEmpty() ? "Hematology-Academy-file" : name).replaceAll("[\\\\/:*?\"<>|]", "_");
            final String type = mime == null || mime.isEmpty() ? "application/octet-stream" : mime;
            try {
                byte[] bytes = Base64.decode(b64, Base64.DEFAULT);
                Uri open = null;
                String where;
                if (Build.VERSION.SDK_INT >= 29) {
                    ContentValues v = new ContentValues();
                    v.put(MediaStore.Downloads.DISPLAY_NAME, safe);
                    v.put(MediaStore.Downloads.MIME_TYPE, type);
                    v.put(MediaStore.Downloads.RELATIVE_PATH, Environment.DIRECTORY_DOWNLOADS + "/Hematology Academy");
                    Uri dst = getContentResolver().insert(MediaStore.Downloads.EXTERNAL_CONTENT_URI, v);
                    if (dst == null) throw new IllegalStateException("no destination");
                    try (OutputStream o = getContentResolver().openOutputStream(dst)) { if (o == null) throw new IllegalStateException("no stream"); o.write(bytes); }
                    open = dst;
                    where = "Downloads/Hematology Academy";
                } else {
                    File dir = getExternalFilesDir(Environment.DIRECTORY_DOWNLOADS);
                    if (dir == null) throw new IllegalStateException("no folder");
                    //noinspection ResultOfMethodCallIgnored
                    dir.mkdirs();
                    try (FileOutputStream o = new FileOutputStream(new File(dir, safe))) { o.write(bytes); }
                    where = dir.getAbsolutePath();
                }
                final Uri openUri = open;
                runOnUiThread(() -> {
                    Toast.makeText(MainActivity.this, "Saved to " + where, Toast.LENGTH_LONG).show();
                    if (openUri != null) {
                        try {
                            Intent i = new Intent(Intent.ACTION_VIEW);
                            i.setDataAndType(openUri, type);
                            i.addFlags(Intent.FLAG_GRANT_READ_URI_PERMISSION);
                            startActivity(i);
                        } catch (Exception ignored) {
                        }
                    }
                });
            } catch (Exception e) {
                runOnUiThread(() -> Toast.makeText(MainActivity.this, "Could not save the file.", Toast.LENGTH_LONG).show());
            }
        }

        @JavascriptInterface
        public void speak(String id, String text, float rate) {
            final String t = text == null ? "" : (text.length() > 3900 ? text.substring(0, 3900) : text);
            runOnUiThread(() -> { ttsStart(); ttsSay(id, t, rate); });
        }

        @JavascriptInterface
        public void stop() {
            runOnUiThread(() -> { ttsPending = null; if (tts != null) tts.stop(); });
        }

        @JavascriptInterface
        public String version() {
            try {
                return String.valueOf(getPackageManager().getPackageInfo(getPackageName(), 0).versionCode);
            } catch (Exception e) {
                return "0";
            }
        }
    }
}
