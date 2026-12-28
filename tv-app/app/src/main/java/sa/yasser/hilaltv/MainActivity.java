package sa.yasser.hilaltv;

import android.app.Activity;
import android.content.Intent;
import android.content.pm.ApplicationInfo;
import android.content.pm.PackageManager;
import android.content.pm.ResolveInfo;
import android.graphics.Bitmap;
import android.graphics.Canvas;
import android.graphics.drawable.Drawable;
import android.os.Bundle;
import android.os.Handler;
import android.os.Looper;
import android.webkit.RenderProcessGoneDetail;
import android.widget.FrameLayout;
import android.util.Base64;
import android.view.KeyEvent;
import android.view.View;
import android.view.WindowManager;
import android.webkit.JavascriptInterface;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import java.io.ByteArrayOutputStream;
import java.util.HashSet;
import java.util.List;
import java.util.Set;
import org.json.JSONArray;
import org.json.JSONObject;

public class MainActivity extends Activity {
    private static final String URL = "https://yasseralsaqabi.github.io/C/tv/";
    private WebView web;
    private FrameLayout root;
    private final Handler h = new Handler(Looper.getMainLooper());
    private volatile long lastBeat = System.currentTimeMillis();
    private int reloads = 0;
    private boolean visible = false;

    // حارس: إذا الصفحة ما نبضت 90 ثانية (تجمّدت)، نعيد تحميلها، وإذا تكرر نعيد بناء العارض
    private final Runnable watchdog = new Runnable() {
        @Override public void run() {
            if (visible && System.currentTimeMillis() - lastBeat > 90000) {
                lastBeat = System.currentTimeMillis();
                if (++reloads >= 3) { reloads = 0; rebuild(); } else { web.resumeTimers(); web.reload(); }
            }
            h.postDelayed(this, 30000);
        }
    };

    @Override
    protected void onCreate(Bundle b) {
        super.onCreate(b);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_KEEP_SCREEN_ON);
        root = new FrameLayout(this);
        setContentView(root);
        makeWeb();
        hideBars();
    }

    // جسر بين الصفحة والتلفزيون: قائمة التطبيقات وتشغيلها
    class Bridge {
        @JavascriptInterface
        public String apps() {
            PackageManager pm = getPackageManager();
            JSONArray out = new JSONArray();
            Set<String> seen = new HashSet<>();
            String[] cats = {Intent.CATEGORY_LEANBACK_LAUNCHER, Intent.CATEGORY_LAUNCHER};
            for (String cat : cats) {
                Intent i = new Intent(Intent.ACTION_MAIN).addCategory(cat);
                List<ResolveInfo> list = pm.queryIntentActivities(i, 0);
                for (ResolveInfo r : list) {
                    String p = r.activityInfo.packageName;
                    if (p.equals(getPackageName()) || seen.contains(p)) continue;
                    seen.add(p);
                    try {
                        ApplicationInfo ai = pm.getApplicationInfo(p, 0);
                        JSONObject o = new JSONObject();
                        o.put("p", p);
                        o.put("l", pm.getApplicationLabel(ai).toString());
                        Drawable d = pm.getApplicationBanner(ai);
                        boolean banner = d != null;
                        if (d == null) d = pm.getApplicationIcon(ai);
                        o.put("b", banner);
                        o.put("sys", (ai.flags & ApplicationInfo.FLAG_SYSTEM) != 0 && (ai.flags & ApplicationInfo.FLAG_UPDATED_SYSTEM_APP) == 0);
                        o.put("img", toB64(d, banner ? 320 : 144, banner ? 180 : 144));
                        out.put(o);
                    } catch (Exception e) { }
                }
            }
            return out.toString();
        }

        @JavascriptInterface
        public void launch(final String p) {
            runOnUiThread(() -> {
                PackageManager pm = getPackageManager();
                Intent i = pm.getLeanbackLaunchIntentForPackage(p);
                if (i == null) i = pm.getLaunchIntentForPackage(p);
                if (i != null) { i.addFlags(Intent.FLAG_ACTIVITY_NEW_TASK); startActivity(i); }
            });
        }

        @JavascriptInterface
        public String version() { return "1.3"; }

        @JavascriptInterface
        public void beat() { lastBeat = System.currentTimeMillis(); reloads = 0; }

        // جلب بيانات من الإنترنت بدون قيود المتصفح
        @JavascriptInterface
        public void httpGet(final int id, final String url) {
            new Thread(() -> {
                boolean ok = false; String body;
                try {
                    java.net.HttpURLConnection c = (java.net.HttpURLConnection) new java.net.URL(url).openConnection();
                    c.setConnectTimeout(12000); c.setReadTimeout(15000);
                    c.setRequestProperty("User-Agent", "BaitHubna/1.2");
                    java.io.InputStream in = c.getResponseCode() < 400 ? c.getInputStream() : c.getErrorStream();
                    ByteArrayOutputStream bo = new ByteArrayOutputStream(); byte[] buf = new byte[8192]; int n;
                    while (in != null && (n = in.read(buf)) > 0) bo.write(buf, 0, n);
                    body = bo.toString("UTF-8"); ok = c.getResponseCode() < 400;
                } catch (Exception e) { body = String.valueOf(e.getMessage()); }
                final String js = "window.__httpCb&&__httpCb(" + id + "," + ok + "," + JSONObject.quote(body) + ")";
                runOnUiThread(() -> web.evaluateJavascript(js, null));
            }).start();
        }
    }

    private static String toB64(Drawable d, int w, int h) {
        Bitmap bm = Bitmap.createBitmap(w, h, Bitmap.Config.ARGB_8888);
        Canvas c = new Canvas(bm);
        d.setBounds(0, 0, w, h);
        d.draw(c);
        ByteArrayOutputStream bo = new ByteArrayOutputStream();
        bm.compress(Bitmap.CompressFormat.PNG, 100, bo);
        return "data:image/png;base64," + Base64.encodeToString(bo.toByteArray(), Base64.NO_WRAP);
    }

    private void makeWeb() {
        web = new WebView(this);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(true);
        s.setDomStorageEnabled(true);
        s.setMediaPlaybackRequiresUserGesture(false);
        web.setBackgroundColor(0xFF302A25);
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean onRenderProcessGone(WebView v, RenderProcessGoneDetail d) { h.post(MainActivity.this::rebuild); return true; }
        });
        web.addJavascriptInterface(new Bridge(), "HomeApp");
        web.setFocusable(true);
        web.setFocusableInTouchMode(true);
        root.addView(web, new FrameLayout.LayoutParams(-1, -1));
        web.loadUrl(URL);
        web.requestFocus();
    }

    private void rebuild() {
        try { root.removeView(web); web.destroy(); } catch (Exception e) { }
        lastBeat = System.currentTimeMillis();
        makeWeb();
    }

    private void hideBars() {
        getWindow().getDecorView().setSystemUiVisibility(
            View.SYSTEM_UI_FLAG_FULLSCREEN | View.SYSTEM_UI_FLAG_HIDE_NAVIGATION | View.SYSTEM_UI_FLAG_IMMERSIVE_STICKY);
    }

    @Override
    public void onWindowFocusChanged(boolean f) { super.onWindowFocusChanged(f); if (f) hideBars(); }

    @Override
    public boolean onKeyDown(int code, KeyEvent e) {
        if (code == KeyEvent.KEYCODE_BACK && web.canGoBack()) { web.goBack(); return true; }
        return super.onKeyDown(code, e);
    }

    @Override
    protected void onResume() { super.onResume(); visible = true; web.onResume(); web.resumeTimers(); lastBeat = System.currentTimeMillis(); h.removeCallbacks(watchdog); h.postDelayed(watchdog, 30000); web.evaluateJavascript("window.onAppResume&&onAppResume()", null); }

    @Override
    protected void onPause() { visible = false; h.removeCallbacks(watchdog); web.onPause(); super.onPause(); }
}
