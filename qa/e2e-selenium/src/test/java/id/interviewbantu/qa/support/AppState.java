package id.interviewbantu.qa.support;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.node.ObjectNode;
import java.io.IOException;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.time.Duration;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.WebDriver;

/**
 * Akses ke state app: preferensi di browser, dan sesi di server lewat API (K-41).
 * Dipakai untuk menyiapkan data uji dan memeriksa hasil, bukan untuk "jalan pintas" aksi user.
 */
public final class AppState {
    private AppState() {}

    private static final ObjectMapper JSON = new ObjectMapper();
    // HTTP/1.1: tawaran naik ke HTTP/2 membuat uvicorn kehilangan isi permintaan (422 "body required").
    private static final HttpClient HTTP = HttpClient.newBuilder().version(HttpClient.Version.HTTP_1_1).build();

    private static Object js(WebDriver d, String script, Object... args) {
        return ((JavascriptExecutor) d).executeScript(script, args);
    }

    /** Mengosongkan data app dan memasang kecepatan suara untuk tes. Panggil saat sudah di origin app. */
    public static void reset(WebDriver d, String uiLang) {
        js(d, "localStorage.clear(); localStorage.setItem('ib.voiceRate', arguments[0]); localStorage.setItem('ib.lang', arguments[1]); sessionStorage.setItem('ib.intro', '1');",
                TestConfig.voiceRate(), uiLang);
    }

    /** Kunjungan pertama: adegan pembuka di landing diputar. reset() melewatinya supaya tes lain tidak menunggu film. */
    public static void firstVisit(WebDriver d) {
        js(d, "sessionStorage.removeItem('ib.intro');");
    }

    /** Membuat sesi lewat API, untuk tes yang fokus ke ruang interview. */
    public static String seedSession(WebDriver d, String type, String role, String persona) {
        ObjectNode body = JSON.createObjectNode().put("type", type).put("role", role).put("persona", persona);
        return call("POST", "", body.toString()).get("id").asText();
    }

    /** Isi sesi menurut server: config, turns, endedAt. Null bila sesi tidak ada atau sudah dihapus. */
    public static JsonNode session(WebDriver d, String id) {
        JsonNode config = call("GET", "/" + id, null);
        if (config == null) return null;
        ObjectNode out = JSON.createObjectNode();
        out.set("config", config);
        out.set("turns", call("GET", "/" + id + "/transcript", null).get("turns"));
        if (config.hasNonNull("ended_at")) out.set("endedAt", config.get("ended_at"));
        return out;
    }

    private static JsonNode call(String method, String path, String body) {
        try {
            var publisher = body == null ? HttpRequest.BodyPublishers.noBody() : HttpRequest.BodyPublishers.ofString(body);
            var request = HttpRequest.newBuilder(URI.create(TestConfig.apiUrl() + "/api/v1/sessions" + path))
                    .timeout(Duration.ofSeconds(20))
                    .header("Content-Type", "application/json")
                    .method(method, publisher)
                    .build();
            var response = HTTP.send(request, HttpResponse.BodyHandlers.ofString());
            if (response.statusCode() == 404) return null;
            if (response.statusCode() >= 300) throw new IllegalStateException(method + " " + path + " dijawab " + response.statusCode() + ": " + response.body());
            return JSON.readTree(response.body());
        } catch (IOException e) {
            throw new IllegalStateException("Server API tidak bisa dihubungi di " + TestConfig.apiUrl() + ". Jalankan dulu: pnpm qa:api-server", e);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
            throw new IllegalStateException(e);
        }
    }

    /** Server tidak terjangkau dari browser: permintaan tidak pernah sampai. */
    public static void cutConnection(WebDriver d) {
        js(d, "window.__fetch ??= window.fetch; window.fetch = () => Promise.reject(new TypeError('offline'));");
    }

    /** Kasus yang lebih licik: server menerima permintaannya, tapi jawabannya hilang di jalan. */
    public static void loseResponses(WebDriver d) {
        js(d, "window.__fetch ??= window.fetch; window.fetch = async (...a) => { await window.__fetch(...a); throw new TypeError('lost'); };");
    }

    public static void restoreConnection(WebDriver d) {
        js(d, "window.fetch = window.__fetch;");
    }

    public static int countTurns(WebDriver d, String id, String speaker) {
        JsonNode s = session(d, id);
        if (s == null) return 0;
        int n = 0;
        for (JsonNode t : s.get("turns")) if (speaker.equals(t.get("speaker").asText())) n++;
        return n;
    }

    public static String sessionIdFromUrl(WebDriver d) {
        String url = d.getCurrentUrl();
        return url.substring(url.lastIndexOf('/') + 1);
    }
}
