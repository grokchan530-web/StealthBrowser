package web.grokchan530.stealthbrowser.preview;

import android.app.Activity;
import android.app.AlertDialog;
import android.graphics.Color;
import android.graphics.drawable.GradientDrawable;
import android.net.Uri;
import android.os.Bundle;
import android.text.InputType;
import android.view.Gravity;
import android.view.View;
import android.view.WindowManager;
import android.view.inputmethod.EditorInfo;
import android.view.inputmethod.InputMethodManager;
import android.webkit.CookieManager;
import android.webkit.PermissionRequest;
import android.webkit.ServiceWorkerController;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebSettings;
import android.webkit.WebStorage;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Button;
import android.widget.EditText;
import android.widget.FrameLayout;
import android.widget.ImageView;
import android.widget.LinearLayout;
import android.widget.TextView;
import android.widget.Toast;

import java.util.Locale;

public final class BrowserActivity extends Activity {
    private static final int PURPLE = 0xffc7a6ff;
    private static final int DARK = 0xff141125;
    private EditText address;
    private FrameLayout content;
    private WebView web;
    private boolean scripts = true, images = true;

    private int dp(int value) {
        return Math.round(value * getResources().getDisplayMetrics().density);
    }

    private Button button(String text, View.OnClickListener action) {
        Button b = new Button(this);
        b.setText(text);
        b.setAllCaps(false);
        b.setTextColor(PURPLE);
        b.setBackgroundColor(DARK);
        b.setMinWidth(0);
        b.setMinimumWidth(dp(48));
        b.setOnClickListener(action);
        return b;
    }

    private TextView label(String text, int size) {
        TextView t = new TextView(this);
        t.setGravity(Gravity.CENTER);
        t.setText(text);
        t.setTextSize(size);
        t.setTextColor(Color.WHITE);
        t.setPadding(dp(18), dp(8), dp(18), dp(8));
        return t;
    }

    @Override public void onCreate(Bundle state) {
        super.onCreate(state);
        getWindow().addFlags(WindowManager.LayoutParams.FLAG_SECURE);
        LinearLayout root = new LinearLayout(this);
        root.setOrientation(LinearLayout.VERTICAL);
        root.setBackgroundColor(DARK);
        root.setOnApplyWindowInsetsListener((v, insets) -> {
            v.setPadding(insets.getSystemWindowInsetLeft(), insets.getSystemWindowInsetTop(),
                         insets.getSystemWindowInsetRight(), insets.getSystemWindowInsetBottom());
            return insets;
        });
        LinearLayout bar = new LinearLayout(this);
        address = new EditText(this);
        address.setInputType(InputType.TYPE_CLASS_TEXT | InputType.TYPE_TEXT_VARIATION_URI
                             | InputType.TYPE_TEXT_FLAG_NO_SUGGESTIONS);
        address.setSingleLine(true);
        address.setTextDirection(View.TEXT_DIRECTION_LTR);
        address.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        address.setSelectAllOnFocus(true);
        address.setHint("Search or enter address");
        address.setTextSize(15);
        address.setImeOptions(EditorInfo.IME_ACTION_GO | EditorInfo.IME_FLAG_NO_PERSONALIZED_LEARNING);
        address.setOnEditorActionListener((v, action, event) -> { navigate(); return true; });
        address.setOnFocusChangeListener((v, focused) -> {
            if (!focused && web != null) address.setText(web.getUrl());
        });
        bar.addView(address, new LinearLayout.LayoutParams(0, dp(54), 1));
        bar.addView(button("Go", v -> navigate()));
        root.addView(bar);
        content = new FrameLayout(this);
        root.addView(content, new LinearLayout.LayoutParams(-1, 0, 1));
        LinearLayout tools = new LinearLayout(this);
        Button[] actions = {
            button("Back", v -> back()),
            button("Reload", v -> { if (web != null) web.reload(); }),
            button("Private", v -> settings()),
            button("Reset", v -> confirmReset())
        };
        for (Button b : actions) tools.addView(b, new LinearLayout.LayoutParams(0, dp(52), 1));
        root.addView(tools);
        setContentView(root);
        CookieManager.getInstance().setAcceptCookie(false);
        ServiceWorkerController.getInstance().getServiceWorkerWebSettings().setBlockNetworkLoads(true);
        home();
    }

    private void home() {
        discard();
        address.setText("");
        LinearLayout panel = new LinearLayout(this);
        panel.setOrientation(LinearLayout.VERTICAL);
        panel.setGravity(Gravity.CENTER);
        panel.setBackground(new GradientDrawable(GradientDrawable.Orientation.TOP_BOTTOM,
            new int[]{DARK, 0xff302154, DARK}));
        ImageView mark = new ImageView(this);
        mark.setImageResource(R.drawable.ghost);
        panel.addView(mark, dp(90), dp(90));
        panel.addView(label("Stealth", 38));
        panel.addView(label("HTTPS only  •  Cookies off", 15));
        panel.addView(label("Search with DuckDuckGo or enter a web address above.", 14));
        panel.addView(button("Privacy controls", v -> settings()));
        content.addView(panel);
    }

    private static boolean allowed(Uri url) {
        return "https".equalsIgnoreCase(url.getScheme()) && url.getHost() != null
            && !url.getHost().isEmpty() && url.getUserInfo() == null;
    }

    private void navigate() {
        String text = address.getText().toString().trim();
        if (text.isEmpty()) return;
        String lower = text.toLowerCase(Locale.ROOT);
        if (!lower.startsWith("https://") && !text.matches("(?i)^[a-z][a-z0-9+.-]*:.*")) {
            text = text.contains(".") && !text.matches(".*\\s+.*") ? "https://" + text
                : "https://duckduckgo.com/?q=" + Uri.encode(text);
        }
        Uri url = Uri.parse(text);
        if (!allowed(url) || text.contains("\\")) {
            Toast.makeText(this, "Use HTTPS without embedded credentials", Toast.LENGTH_LONG).show();
            return;
        }
        getSystemService(InputMethodManager.class).hideSoftInputFromWindow(address.getWindowToken(), 0);
        address.clearFocus();
        if (web == null) createBrowser();
        web.requestFocus();
        web.loadUrl(url.toString());
    }

    private void createBrowser() {
        content.removeAllViews();
        web = new WebView(this);
        web.setImportantForAutofill(View.IMPORTANT_FOR_AUTOFILL_NO_EXCLUDE_DESCENDANTS);
        WebSettings s = web.getSettings();
        s.setJavaScriptEnabled(scripts);
        s.setLoadsImagesAutomatically(images);
        s.setCacheMode(WebSettings.LOAD_NO_CACHE);
        s.setDomStorageEnabled(false);
        s.setAllowFileAccess(false);
        s.setAllowContentAccess(false);
        s.setGeolocationEnabled(false);
        s.setJavaScriptCanOpenWindowsAutomatically(false);
        s.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        s.setSafeBrowsingEnabled(true);
        CookieManager.getInstance().setAcceptThirdPartyCookies(web, false);
        web.setDownloadListener((url, agent, disposition, mime, size) ->
            Toast.makeText(this, "Downloads disabled", Toast.LENGTH_SHORT).show());
        web.setWebChromeClient(new WebChromeClient() {
            @Override public void onPermissionRequest(PermissionRequest request) { request.deny(); }
        });
        web.setWebViewClient(new WebViewClient() {
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest request) {
                return !allowed(request.getUrl());
            }

            @Override public void doUpdateVisitedHistory(WebView view, String url, boolean reload) {
                if (view == web && !address.hasFocus()) address.setText(url);
            }
        });
        content.addView(web);
    }

    private void settings() {
        new AlertDialog.Builder(this).setTitle("Private browsing")
            .setMultiChoiceItems(new String[]{"Block JavaScript", "Block images"},
                new boolean[]{!scripts, !images}, (dialog, index, checked) -> {
                    if (index == 0) scripts = !checked;
                    else images = !checked;
                })
            .setNeutralButton("Privacy details", (dialog, which) -> new AlertDialog.Builder(this)
                .setTitle("Android WebView")
                .setMessage("HTTPS only. Cookies, DOM storage, file access and site permissions are blocked. "
                    + "Sites may still see your public IP and fingerprint your device. "
                    + "WebView can retain data on disk. Reset clears browsing history, web storage and cache.")
                .setPositiveButton("OK", null).show())
            .setPositiveButton("Done", null)
            .setOnDismissListener(dialog -> {
                if (web != null) {
                    web.getSettings().setJavaScriptEnabled(scripts);
                    web.getSettings().setLoadsImagesAutomatically(images);
                    web.reload();
                }
            }).show();
    }

    private void confirmReset() {
        new AlertDialog.Builder(this).setTitle("End this session?")
            .setMessage("Close the page and clear browsing data.")
            .setPositiveButton("Reset", (dialog, which) -> home())
            .setNegativeButton("Cancel", null).show();
    }

    private void discard() {
        if (web != null) {
            web.stopLoading();
            web.clearHistory();
            web.clearCache(true);
            content.removeView(web);
            web.destroy();
            web = null;
        }
        content.removeAllViews();
        WebStorage.getInstance().deleteAllData();
        CookieManager.getInstance().removeAllCookies(null);
    }

    private void back() {
        if (web == null) finish();
        else if (web.canGoBack()) web.goBack();
        else home();
    }

    @Override public void onBackPressed() { back(); }

    @Override protected void onDestroy() {
        discard();
        super.onDestroy();
    }
}
