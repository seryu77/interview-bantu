package id.interviewbantu.qa.explorer;

import id.interviewbantu.qa.explorer.ClickRecord.Outcome;
import id.interviewbantu.qa.explorer.ClickRecord.Severity;
import id.interviewbantu.qa.support.BrowserErrors;
import id.interviewbantu.qa.support.TestConfig;
import java.net.URI;
import java.util.ArrayList;
import java.util.HashSet;
import java.util.List;
import java.util.Map;
import java.util.Random;
import java.util.Set;
import org.openqa.selenium.By;
import org.openqa.selenium.ElementClickInterceptedException;
import org.openqa.selenium.ElementNotInteractableException;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.Keys;
import org.openqa.selenium.StaleElementReferenceException;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;

/**
 * Penjelajah "pengguna awam": orang yang baru pertama kali membuka aplikasi, tidak membaca petunjuk,
 * dan mengklik apa saja yang terlihat bisa diklik dalam urutan acak.
 *
 * Setiap klik dicatat: apa yang terjadi, apakah muncul error JavaScript, apakah user tersesat
 * ke halaman 404 atau halaman kosong, dan apakah ada tombol yang tidak bereaksi apa pun.
 * Urutan acak memakai seed tetap (lihat TestConfig.seed), jadi temuan bisa diulang persis.
 */
public class NaiveUserExplorer {

    /** Cara mencapai keadaan awal skenario, misalnya membuka halaman lalu maju ke langkah 3. */
    @FunctionalInterface
    public interface StartState {
        void reach(WebDriver driver);
    }

    private static final String CANDIDATES_JS = """
            const sel = 'button, a[href], [role=button], [role=radio], [role=tab], input[type=checkbox], input[type=radio], summary, label';
            const out = [];
            const seen = {};
            document.querySelectorAll('[data-qa-pick]').forEach(e => e.removeAttribute('data-qa-pick'));
            document.querySelectorAll(sel).forEach(el => {
              // Input radio/checkbox yang disembunyikan diwakili label-nya.
              if (el.tagName === 'INPUT' && el.closest('label')) return;
              const r = el.getBoundingClientRect();
              const st = getComputedStyle(el);
              const visible = r.width > 4 && r.height > 4 && st.visibility !== 'hidden' && st.display !== 'none' && Number(st.opacity) > 0.05;
              if (!visible) return;
              if (el.disabled || el.getAttribute('aria-disabled') === 'true') return;
              const name = (el.getAttribute('aria-label') || el.innerText || el.getAttribute('title') || el.value || '').trim().replace(/\\s+/g, ' ').slice(0, 60);
              const key = el.tagName + '|' + (el.dataset.testid || '') + '|' + name;
              seen[key] = (seen[key] || 0) + 1;
              const sig = key + '#' + seen[key];
              el.setAttribute('data-qa-pick', String(out.length));
              out.push({ sig, name, tag: el.tagName.toLowerCase(), testid: el.dataset.testid || '', href: el.getAttribute('href') || '' });
            });
            return out;
            """;

    private static final String SNAPSHOT_JS = """
            const states = [...document.querySelectorAll('[aria-expanded],[aria-pressed],[aria-checked],input,textarea')]
              .map(e => [e.getAttribute('aria-expanded'), e.getAttribute('aria-pressed'), e.getAttribute('aria-checked'), e.checked, e.value && e.value.length].join(',')).join(';');
            const text = document.body.innerText;
            let h = 0;
            for (let i = 0; i < text.length; i++) h = (h * 31 + text.charCodeAt(i)) | 0;
            return {
              path: location.pathname + location.search + location.hash,
              textLength: text.trim().length,
              hash: String(h) + '|' + states + '|' + Math.round(window.scrollY / 40) + '|' + document.querySelectorAll('[role=alert]').length,
              dialog: !!document.querySelector('[role=dialog]'),
              notFound: !!document.querySelector('[data-testid=not-found]')
            };
            """;

    private final WebDriver driver;
    private final Random random;
    private final String baseHost;

    public NaiveUserExplorer(WebDriver driver) {
        this(driver, TestConfig.seed());
    }

    public NaiveUserExplorer(WebDriver driver, long seed) {
        this.driver = driver;
        this.random = new Random(seed);
        this.baseHost = URI.create(TestConfig.baseUrl()).getHost();
    }

    private Object js(String script, Object... args) {
        return ((JavascriptExecutor) driver).executeScript(script, args);
    }

    @SuppressWarnings("unchecked")
    private List<Map<String, Object>> candidates() {
        return (List<Map<String, Object>>) js(CANDIDATES_JS);
    }

    @SuppressWarnings("unchecked")
    private Map<String, Object> snapshot() {
        return (Map<String, Object>) js(SNAPSHOT_JS);
    }

    private void reset(StartState start) {
        start.reach(driver);
        BrowserErrors.install(driver);
        BrowserErrors.drain(driver);
        stubPrint();
    }

    /**
     * Dialog cetak bawaan browser memblokir WebDriver. Kita ganti window.print dengan penghitung,
     * seolah user membuka dialog cetak lalu menutupnya.
     */
    private void stubPrint() {
        js("window.__ibPrinted = window.__ibPrinted || 0; window.print = () => { window.__ibPrinted++; };");
    }

    private long printCount() {
        Object v = js("return window.__ibPrinted || 0;");
        return v instanceof Number n ? n.longValue() : 0;
    }

    /** Klik acak sampai semua elemen yang terlihat sudah dicoba atau batas klik tercapai. */
    public List<ClickRecord> explore(String scenario, StartState start, int maxClicks) {
        List<ClickRecord> records = new ArrayList<>();
        Set<String> tried = new HashSet<>();
        reset(start);
        int clicks = 0;
        int resetsWithoutProgress = 0;

        while (clicks < maxClicks) {
            List<Map<String, Object>> all = candidates();
            List<Map<String, Object>> fresh = all.stream().filter(c -> !tried.contains((String) c.get("sig"))).toList();
            if (fresh.isEmpty()) break;

            Map<String, Object> pick = fresh.get(random.nextInt(fresh.size()));
            String sig = (String) pick.get("sig");
            tried.add(sig);
            String name = (String) pick.get("name");
            String desc = describe(pick);
            int index = all.indexOf(pick);

            if (name.isBlank()) {
                records.add(new ClickRecord(scenario, desc, Outcome.MISSING_NAME, "Pembaca layar tidak bisa menyebut tombol ini", Severity.WARNING));
            }

            String href = (String) pick.get("href");
            if (href.startsWith("http") && !href.contains(baseHost)) {
                records.add(new ClickRecord(scenario, desc, Outcome.LEFT_APP, href, Severity.INFO));
                continue;
            }

            Map<String, Object> before = snapshot();
            long printsBefore = printCount();
            try {
                WebElement el = driver.findElement(By.cssSelector("[data-qa-pick='" + index + "']"));
                js("arguments[0].scrollIntoView({block:'center'});", el);
                sleep(150);
                before = snapshot();
                el.click();
            } catch (ElementClickInterceptedException e) {
                records.add(new ClickRecord(scenario, desc, Outcome.CLICK_BLOCKED, firstLine(e.getMessage()), Severity.WARNING));
                clicks++;
                continue;
            } catch (ElementNotInteractableException | StaleElementReferenceException e) {
                continue;
            }
            clicks++;
            sleep(650);

            Map<String, Object> after;
            String currentUrl = driver.getCurrentUrl();
            if (!URI.create(currentUrl).getHost().equals(baseHost)) {
                records.add(new ClickRecord(scenario, desc, Outcome.LEFT_APP, currentUrl, Severity.INFO));
                reset(start);
                continue;
            }
            after = snapshot();

            if (printCount() > printsBefore) {
                records.add(new ClickRecord(scenario, desc, Outcome.DIALOG_OPENED, "Dialog cetak browser terbuka (ditutup otomatis oleh tes)", Severity.OK));
                continue;
            }

            List<String> errors = BrowserErrors.drain(driver);
            if (!errors.isEmpty()) {
                records.add(new ClickRecord(scenario, desc, Outcome.JS_ERROR, String.join(" | ", errors), Severity.BUG));
            }

            boolean navigated = !after.get("path").equals(before.get("path"));
            if (navigated) {
                String to = (String) after.get("path");
                if (Boolean.TRUE.equals(after.get("notFound"))) {
                    records.add(new ClickRecord(scenario, desc, Outcome.NOT_FOUND, to, Severity.BUG));
                } else if (((Number) after.get("textLength")).intValue() < 20) {
                    records.add(new ClickRecord(scenario, desc, Outcome.BLANK_PAGE, to, Severity.BUG));
                } else if (pathOnly(to).equals(pathOnly((String) before.get("path")))) {
                    // Hanya hash berubah (link ke bagian di halaman yang sama).
                    records.add(new ClickRecord(scenario, desc, Outcome.UI_CHANGED, "gulir ke " + to, Severity.OK));
                    continue;
                } else {
                    records.add(new ClickRecord(scenario, desc, Outcome.NAVIGATED, to, Severity.OK));
                }
                reset(start);
                resetsWithoutProgress++;
                if (resetsWithoutProgress > maxClicks) break;
                continue;
            }

            if (Boolean.TRUE.equals(after.get("dialog")) && !Boolean.TRUE.equals(before.get("dialog"))) {
                // User bingung lalu menekan Escape untuk keluar dari dialog.
                driver.findElement(By.tagName("body")).sendKeys(Keys.ESCAPE);
                sleep(450);
                boolean closed = !Boolean.TRUE.equals(snapshot().get("dialog"));
                records.add(new ClickRecord(scenario, desc, Outcome.DIALOG_OPENED,
                        closed ? "Escape menutup dialog" : "Escape TIDAK menutup dialog", closed ? Severity.OK : Severity.WARNING));
                if (!closed) reset(start);
                continue;
            }

            if (!after.get("hash").equals(before.get("hash"))) {
                records.add(new ClickRecord(scenario, desc, Outcome.UI_CHANGED, "", Severity.OK));
            } else {
                records.add(new ClickRecord(scenario, desc, Outcome.NO_VISIBLE_CHANGE, "Kemungkinan tombol mati, atau keadaan sudah sama", Severity.INFO));
            }
        }
        return records;
    }

    private static String describe(Map<String, Object> c) {
        String name = (String) c.get("name");
        String testid = (String) c.get("testid");
        String base = c.get("tag") + " \"" + (name.isBlank() ? "(tanpa nama)" : name) + "\"";
        return testid.isBlank() ? base : base + " [" + testid + "]";
    }

    private static String pathOnly(String p) {
        int i = p.indexOf('#');
        String noHash = i < 0 ? p : p.substring(0, i);
        int q = noHash.indexOf('?');
        return q < 0 ? noHash : noHash.substring(0, q);
    }

    private static String firstLine(String s) {
        if (s == null) return "";
        int i = s.indexOf('\n');
        return (i < 0 ? s : s.substring(0, i)).trim();
    }

    private static void sleep(long ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }
}
