/* Android app sign-in hand-off (Dec 31). Google does not allow its sign-in inside an app's web view,
   so the Hematology Academy app opens app-signin.html in the phone's browser, which marks the browser
   (localStorage ha-app-signin) and starts the usual sign-in. When the sign-in comes back here with its
   tokens in the address, this script takes them out of the address before the site's own sign-in code
   can read them (so the browser itself stays signed out and nothing renews the app's sign-in behind
   it) and moves to app-return.html, which hands them to the app. Inside the app, and for every visitor
   who did not start from the app in the last 15 minutes, it does nothing. */
(function () {
  try {
    var h = location.hash || "";
    if (h.indexOf("access_token=") < 0) return;
    if (/HAApp\//.test(navigator.userAgent || "")) return;
    var t = +(localStorage.getItem("ha-app-signin") || 0);
    if (!t || Date.now() - t > 15 * 60 * 1000) return;
    localStorage.removeItem("ha-app-signin");
    history.replaceState(null, "", location.pathname + location.search);
    location.replace("app-return.html" + h);
  } catch (e) {}
})();
