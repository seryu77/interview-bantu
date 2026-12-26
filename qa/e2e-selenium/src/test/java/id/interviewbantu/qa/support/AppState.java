package id.interviewbantu.qa.support;

import com.fasterxml.jackson.databind.JsonNode;
import com.fasterxml.jackson.databind.ObjectMapper;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.WebDriver;

/**
 * Akses ke state app yang tersimpan di localStorage (hanya teks, sesuai kebijakan privasi app).
 * Dipakai untuk menyiapkan data uji dan memeriksa hasil, bukan untuk "jalan pintas" aksi user.
 */
public final class AppState {
    private AppState() {}

    private static final ObjectMapper JSON = new ObjectMapper();
    public static final String SESSIONS_KEY = "ib.sessions.v1";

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

    /** Membuat sesi langsung di storage, untuk tes yang fokus ke ruang interview. */
    public static String seedSession(WebDriver d, String type, String role, String persona) {
        String id = "s-qa-" + Long.toString(System.nanoTime(), 36);
        js(d, """
                const [id, type, role, persona] = arguments;
                const all = JSON.parse(localStorage.getItem('ib.sessions.v1') || '{}');
                all[id] = { config: { id, type, role, jd: '', level: 'junior', persona, lang: 'en', camera: false, createdAt: Date.now() }, turns: [] };
                localStorage.setItem('ib.sessions.v1', JSON.stringify(all));
                """, id, type, role, persona);
        return id;
    }

    public static JsonNode session(WebDriver d, String id) {
        try {
            Object raw = js(d, "return localStorage.getItem('ib.sessions.v1');");
            if (raw == null) return null;
            JsonNode all = JSON.readTree(raw.toString());
            return all.get(id);
        } catch (Exception e) {
            throw new IllegalStateException("Gagal membaca sesi dari localStorage", e);
        }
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
