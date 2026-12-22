package id.interviewbantu.qa.support;

/** Konfigurasi dari system property (lihat pom.xml) atau environment variable. */
public final class TestConfig {
    private TestConfig() {}

    private static String get(String key, String env, String fallback) {
        String v = System.getProperty(key);
        if (v == null || v.isBlank()) v = System.getenv(env);
        return v == null || v.isBlank() ? fallback : v.trim();
    }

    public static String baseUrl() {
        String url = get("baseUrl", "BASE_URL", "http://localhost:5173");
        return url.endsWith("/") ? url.substring(0, url.length() - 1) : url;
    }

    /** Alamat server API (FastAPI), untuk tes REST Assured. */
    public static String apiUrl() {
        String url = get("apiUrl", "API_URL", "http://localhost:8000");
        return url.endsWith("/") ? url.substring(0, url.length() - 1) : url;
    }

    public static String browser() {
        return get("browser", "BROWSER", "firefox").toLowerCase();
    }

    public static boolean headless() {
        return Boolean.parseBoolean(get("headless", "HEADLESS", "true"));
    }

    /** Pengali kecepatan suara interviewer di app (localStorage ib.voiceRate). */
    public static String voiceRate() {
        return get("voiceRate", "VOICE_RATE", "6");
    }

    /** Seed acak untuk penjelajah, supaya urutan klik bisa diulang persis. */
    public static long seed() {
        return Long.parseLong(get("seed", "SEED", "20260208"));
    }
}
