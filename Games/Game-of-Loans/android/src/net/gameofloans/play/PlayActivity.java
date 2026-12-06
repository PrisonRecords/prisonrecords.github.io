package net.gameofloans.play;

import android.app.Activity;
import android.app.AlertDialog;
import android.content.ActivityNotFoundException;
import android.content.Intent;
import android.graphics.Color;
import android.net.Uri;
import android.os.Bundle;
import android.view.View;
import android.view.ViewGroup;
import android.webkit.JavascriptInterface;
import android.webkit.RenderProcessGoneDetail;
import android.webkit.ValueCallback;
import android.webkit.WebChromeClient;
import android.webkit.WebResourceRequest;
import android.webkit.WebResourceResponse;
import android.webkit.WebSettings;
import android.webkit.WebView;
import android.webkit.WebViewClient;
import android.widget.Toast;

import org.json.JSONException;
import org.json.JSONObject;

import java.io.ByteArrayInputStream;
import java.io.IOException;
import java.io.OutputStream;
import java.nio.charset.StandardCharsets;
import java.util.Locale;

/** Read-only bundled pages live under a synthetic HTTPS origin. No Internet permission. */
public final class PlayActivity extends Activity {
    private static final String HOST = "gameofloans.invalid";
    private static final String ORIGIN = "https://" + HOST;
    private static final int IMPORT = 200, EXPORT = 201, MAX_SAVE_BYTES = 1024 * 1024;
    private WebView game;
    private ValueCallback<Uri[]> importCallback;
    private String pendingExport;
    private String lastPage = "index.html";

    @Override public void onCreate(Bundle saved) {
        super.onCreate(saved);
        if (saved != null && saved.getBoolean("exportInFlight", false)) {
            pendingExport = getPreferences(MODE_PRIVATE).getString("pendingExport", null);
        } else {
            getPreferences(MODE_PRIVATE).edit().remove("pendingExport").apply();
        }
        game = new WebView(this);
        game.setBackgroundColor(Color.rgb(20, 28, 32));
        // The API 35 edge-to-edge default draws behind system bars; keep controls reachable.
        game.setOnApplyWindowInsetsListener((v, insets) -> {
            v.setPadding(insets.getSystemWindowInsetLeft(), insets.getSystemWindowInsetTop(),
                    insets.getSystemWindowInsetRight(), insets.getSystemWindowInsetBottom());
            return insets.consumeSystemWindowInsets();
        });
        setContentView(game);
        WebSettings settings = game.getSettings();
        settings.setJavaScriptEnabled(true);
        settings.setDomStorageEnabled(true);
        settings.setAllowFileAccess(false);
        settings.setAllowContentAccess(false);
        settings.setSupportMultipleWindows(false);
        settings.setMixedContentMode(WebSettings.MIXED_CONTENT_NEVER_ALLOW);
        settings.setCacheMode(WebSettings.LOAD_NO_CACHE);
        game.setOverScrollMode(View.OVER_SCROLL_NEVER);
        game.addJavascriptInterface(new Files(), "GameOfLoansFiles");
        game.setWebViewClient(new WebViewClient() {
            @Override public WebResourceResponse shouldInterceptRequest(WebView view, WebResourceRequest r) {
                // The compiled game embeds illustration, font and audio bytes as data URLs.
                // Let Chromium decode those trusted subresources while keeping navigation local.
                Uri url = r.getUrl();
                if (!r.isForMainFrame() && "data".equals(url.getScheme())) {
                    String type = url.getEncodedSchemeSpecificPart();
                    if (type.startsWith("image/") || type.startsWith("audio/") ||
                            type.startsWith("font/") || type.startsWith("application/font-")) return null;
                }
                String page = pageName(url);
                if (page != null && "GET".equals(r.getMethod())) {
                    try {
                        return new WebResourceResponse("text/html", "UTF-8", getAssets().open(page));
                    } catch (IOException e) { /* Deliver a local 404. */ }
                }
                return new WebResourceResponse("text/plain", "UTF-8", 404, "Not found", null,
                        new ByteArrayInputStream(new byte[0]));
            }
            @Override public void onPageFinished(WebView view, String url) {
                String name = pageName(Uri.parse(url));
                if (name != null) lastPage = name;
            }
            @Override public boolean onRenderProcessGone(WebView view, RenderProcessGoneDetail detail) {
                // Android may reclaim the renderer independently of the activity.
                // Keep controls responsive and allow an explicit retry without a crash loop.
                if (view.getParent() instanceof ViewGroup) ((ViewGroup) view.getParent()).removeView(view);
                view.destroy();
                game = null;
                boolean es = "es".equals(getPreferences(MODE_PRIVATE).getString("locale", "en"));
                new AlertDialog.Builder(PlayActivity.this)
                    .setTitle(es ? "Se cerró la vista del juego" : "The game view closed")
                    .setMessage(es ? "Vuelve a abrir el capítulo. Puedes cargar tu partida guardada." :
                                      "Reopen the chapter. You can load a saved game after it opens.")
                    .setPositiveButton(es ? "Reabrir" : "Reopen", (dialog, which) -> {
                        Intent next = new Intent(PlayActivity.this, PlayActivity.class);
                        next.putExtra("retryPage", lastPage);
                        finish();
                        startActivity(next);
                    })
                    .setNegativeButton(es ? "Salir" : "Exit", (dialog, which) -> finish())
                    .setOnCancelListener(dialog -> finish()).show();
                return true;
            }
            @Override public boolean shouldOverrideUrlLoading(WebView view, WebResourceRequest r) {
                if (pageName(r.getUrl()) != null) return false;
                if (r.isForMainFrame() && r.hasGesture()) openExternal(r.getUrl());
                return true;
            }
        });
        game.setWebChromeClient(new WebChromeClient() {
            @Override public boolean onShowFileChooser(WebView view, ValueCallback<Uri[]> result,
                    FileChooserParams params) {
                if (importCallback != null) importCallback.onReceiveValue(null);
                importCallback = result;
                Intent choose = new Intent(Intent.ACTION_OPEN_DOCUMENT);
                choose.addCategory(Intent.CATEGORY_OPENABLE);
                choose.setType("*/*"); // Some providers mark .json as plain text.
                choose.putExtra(Intent.EXTRA_MIME_TYPES, new String[]{"application/json","text/plain","application/octet-stream"});
                try { startActivityForResult(choose, IMPORT); }
                catch (ActivityNotFoundException e) { importCallback.onReceiveValue(null); importCallback = null; message("files"); }
                return true;
            }
        });
        // File/locale persistence is user-selected. A normal cold launch starts a fresh take.
        if (saved != null && game.restoreState(saved) != null) return;
        String system = Locale.getDefault().getLanguage();
        String lang = getPreferences(MODE_PRIVATE).getString("locale", "es".equals(system) ? "es" : "en");
        String retry = getIntent().getStringExtra("retryPage");
        String startPage = "offices.html".equals(retry) || "harbor.html".equals(retry) ? retry : "index.html";
        lastPage = startPage;
        game.loadUrl(ORIGIN + "/" + startPage + "?lang=" + ("es".equals(lang) ? "es" : "en"));
    }

    private String pageName(Uri uri) {
        if (!"https".equals(uri.getScheme()) || !HOST.equals(uri.getHost()) ||
                uri.getPort() != -1 || uri.getUserInfo() != null) return null;
        String path = uri.getPath();
        if ("/index.html".equals(path) || "/".equals(path)) return "index.html";
        if ("/harbor.html".equals(path)) return "harbor.html";
        if ("/offices.html".equals(path)) return "offices.html";
        return null;
    }

    private void openExternal(Uri uri) {
        if (!"https".equals(uri.getScheme()) || uri.getHost() == null ||
                uri.getUserInfo() != null || uri.getPort() != -1 || HOST.equals(uri.getHost())) return;
        try { startActivity(new Intent(Intent.ACTION_VIEW, uri).addCategory(Intent.CATEGORY_BROWSABLE)); }
        catch (ActivityNotFoundException e) { message("browser"); }
    }

    public final class Files {
        @JavascriptInterface public void rememberLanguage(String language) {
            if ("en".equals(language) || "es".equals(language))
                getPreferences(MODE_PRIVATE).edit().putString("locale", language).apply();
        }

        @JavascriptInterface public void openSource(String url) {
            if (url != null && url.length() < 4096) runOnUiThread(() -> openExternal(Uri.parse(url)));
        }

        @JavascriptInterface public void exportJson(String suggested, String json) {
            if (json == null || json.length() > MAX_SAVE_BYTES ||
                    json.getBytes(StandardCharsets.UTF_8).length > MAX_SAVE_BYTES) return;
            try { new JSONObject(json); } catch (JSONException e) { return; }
            String name = suggested != null && suggested.matches("[A-Za-z0-9_.-]{1,95}\\.json")
                    ? suggested : "game-of-loans-save.json";
            runOnUiThread(() -> {
                if (pendingExport != null) return;
                pendingExport = json;
                // The document chooser can outlive this process. Keep the small, game-only
                // JSON in private preferences until the activity receives its result.
                getPreferences(MODE_PRIVATE).edit().putString("pendingExport", json).apply();
                Intent intent = new Intent(Intent.ACTION_CREATE_DOCUMENT);
                intent.addCategory(Intent.CATEGORY_OPENABLE);
                intent.setType("application/json");
                intent.putExtra(Intent.EXTRA_TITLE, name);
                try { startActivityForResult(intent, EXPORT); }
                catch (ActivityNotFoundException e) {
                    pendingExport = null;
                    getPreferences(MODE_PRIVATE).edit().remove("pendingExport").apply();
                    message("files");
                }
            });
        }
    }

    @Override protected void onActivityResult(int request, int result, Intent data) {
        super.onActivityResult(request, result, data);
        Uri selected = result == RESULT_OK && data != null ? data.getData() : null;
        if (selected != null && !"content".equals(selected.getScheme())) selected = null;
        if (request == IMPORT && importCallback != null) {
            importCallback.onReceiveValue(selected == null ? null : new Uri[]{selected});
            importCallback = null;
        } else if (request == EXPORT) {
            String text = pendingExport;
            pendingExport = null;
            getPreferences(MODE_PRIVATE).edit().remove("pendingExport").apply();
            if (selected != null && text != null) {
                try (OutputStream out = getContentResolver().openOutputStream(selected, "wt")) {
                    if (out == null) throw new IOException("empty stream");
                    out.write(text.getBytes(StandardCharsets.UTF_8));
                    message("saved");
                } catch (IOException | SecurityException e) { message("failed"); }
            }
        }
    }

    private void message(String type) {
        boolean es = "es".equals(getPreferences(MODE_PRIVATE).getString("locale", "en"));
        String text;
        if ("saved".equals(type)) text = es ? "Partida guardada." : "Game saved.";
        else if ("files".equals(type)) text = es ? "No se encontró un selector de archivos." : "A file picker is unavailable.";
        else if ("browser".equals(type)) text = es ? "No se encontró un navegador." : "No browser is available.";
        else text = es ? "No se pudo guardar la partida." : "Could not write the save file.";
        Toast.makeText(this, text, Toast.LENGTH_SHORT).show();
    }

    @Override public void onBackPressed() { if (game != null && game.canGoBack()) game.goBack(); else super.onBackPressed(); }
    @Override protected void onPause() { if (game != null) game.onPause(); super.onPause(); }
    @Override protected void onResume() { super.onResume(); if (game != null) game.onResume(); }
    @Override protected void onSaveInstanceState(Bundle out) {
        super.onSaveInstanceState(out);
        if (game != null) game.saveState(out);
        out.putBoolean("exportInFlight", pendingExport != null);
    }
    @Override protected void onDestroy() {
        if (importCallback != null) importCallback.onReceiveValue(null);
        if (game != null) {
            game.removeJavascriptInterface("GameOfLoansFiles");
            game.destroy();
        }
        super.onDestroy();
    }
}
