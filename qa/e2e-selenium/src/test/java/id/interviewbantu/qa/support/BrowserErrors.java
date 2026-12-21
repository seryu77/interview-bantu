package id.interviewbantu.qa.support;

import java.util.ArrayList;
import java.util.List;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.WebDriver;

/**
 * Menangkap error JavaScript di halaman (window.onerror, promise yang gagal, console.error).
 * Firefox tidak menyediakan log browser lewat WebDriver, jadi kita pasang penangkap sendiri.
 * Penangkap dipasang ulang setiap kali dokumen baru dimuat. Error yang terjadi sebelum
 * penangkap terpasang tidak tercatat.
 */
public final class BrowserErrors {
    private BrowserErrors() {}

    private static final String INSTALL = """
            if (!window.__ibErrors) {
              window.__ibErrors = [];
              window.addEventListener('error', e => window.__ibErrors.push('error: ' + e.message));
              window.addEventListener('unhandledrejection', e => window.__ibErrors.push('promise: ' + String(e.reason)));
              const orig = console.error.bind(console);
              console.error = (...a) => { window.__ibErrors.push('console.error: ' + a.map(String).join(' ').slice(0, 300)); orig(...a); };
            }
            """;

    public static void install(WebDriver driver) {
        ((JavascriptExecutor) driver).executeScript(INSTALL);
    }

    @SuppressWarnings("unchecked")
    public static List<String> drain(WebDriver driver) {
        Object r = ((JavascriptExecutor) driver).executeScript(
                "const e = window.__ibErrors || []; window.__ibErrors = []; return e;");
        return r instanceof List<?> l ? new ArrayList<>((List<String>) l) : List.of();
    }
}
