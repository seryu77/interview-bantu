package id.interviewbantu.qa.tests;

import static org.assertj.core.api.Assertions.assertThat;

import id.interviewbantu.qa.explorer.ClickRecord;
import id.interviewbantu.qa.explorer.ClickRecord.Severity;
import id.interviewbantu.qa.explorer.ExplorationReport;
import id.interviewbantu.qa.explorer.NaiveUserExplorer;
import id.interviewbantu.qa.pages.LandingPage;
import id.interviewbantu.qa.pages.ReportPage;
import id.interviewbantu.qa.pages.RoomPage;
import id.interviewbantu.qa.pages.SetupPage;
import id.interviewbantu.qa.support.AppState;
import id.interviewbantu.qa.support.BaseTest;
import id.interviewbantu.qa.support.DriverFactory;
import id.interviewbantu.qa.support.TestConfig;
import java.nio.file.Path;
import java.util.List;
import org.junit.jupiter.api.AfterAll;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.openqa.selenium.WebDriver;

/**
 * Klik semua tombol di setiap halaman dalam urutan acak, seperti pengguna yang belum tahu arah.
 * Tes gagal jika ada temuan tingkat BUG (error JavaScript, halaman kosong, link ke 404).
 * WARNING dan INFO dicatat di laporan untuk ditinjau manusia.
 */
@DisplayName("Eksplorasi: klik semua tombol")
class ExploratoryClickAllTest extends BaseTest {

    private List<ClickRecord> run(String scenario, NaiveUserExplorer.StartState start, int maxClicks) {
        List<ClickRecord> records = new NaiveUserExplorer(driver).explore(scenario, start, maxClicks);
        ExplorationReport.add(records);
        assertThat(records).as("penjelajah harus benar-benar mengklik sesuatu").isNotEmpty();
        assertThat(records.stream().filter(r -> r.severity() == Severity.BUG).toList())
                .as("temuan tingkat BUG di " + scenario)
                .isEmpty();
        return records;
    }

    private static void go(WebDriver d, String path) {
        d.get(TestConfig.baseUrl() + path);
    }

    @Test
    @DisplayName("Landing (desktop)")
    void landingDesktop() {
        run("Landing (desktop)", d -> {
            go(d, "/");
            new LandingPage(d).waitLoaded();
        }, 60);
    }

    @Test
    @DisplayName("Landing (layar HP)")
    void landingPhone() {
        driver.manage().window().setSize(DriverFactory.PHONE);
        run("Landing (HP)", d -> {
            go(d, "/");
            new LandingPage(d).waitLoaded();
        }, 40);
    }

    @Test
    @DisplayName("Wizard langkah 1: pilih tipe")
    void setupStep1() {
        run("Wizard langkah 1", d -> {
            go(d, "/mulai");
            new SetupPage(d).waitLoaded();
        }, 30);
    }

    @Test
    @DisplayName("Wizard langkah 2: detail lowongan")
    void setupStep2() {
        run("Wizard langkah 2", d -> {
            go(d, "/mulai?tipe=behavioral");
            new SetupPage(d).waitLoaded().nextExpecting(2);
        }, 30);
    }

    @Test
    @DisplayName("Wizard langkah 3: cek perangkat")
    void setupStep3() {
        run("Wizard langkah 3", d -> {
            go(d, "/mulai?tipe=screening");
            new SetupPage(d).waitLoaded().nextExpecting(2).role("Tester").nextExpecting(3);
        }, 30);
    }

    @Test
    @DisplayName("Wizard langkah 4: ringkasan")
    void setupStep4() {
        run("Wizard langkah 4", d -> {
            go(d, "/mulai?tipe=screening");
            new SetupPage(d).waitLoaded().nextExpecting(2).role("Tester").nextExpecting(3).consent(true).nextExpecting(4);
        }, 30);
    }

    @Test
    @DisplayName("Ruang interview saat giliran user menjawab")
    void room() {
        run("Ruang interview", d -> {
            go(d, "/privasi");
            String id = AppState.seedSession(d, "behavioral", "Explorer", "friendly");
            go(d, "/sesi/" + id);
            new RoomPage(d).waitLoaded().waitForMyTurn();
        }, 30);
    }

    @Test
    @DisplayName("Laporan contoh")
    void sampleReport() {
        run("Laporan contoh", d -> {
            go(d, "/laporan/contoh");
            new ReportPage(d).waitLoaded();
        }, 40);
    }

    @Test
    @DisplayName("Halaman privasi dan 404")
    void privacyAndNotFound() {
        run("Privasi", d -> {
            go(d, "/privasi");
            new LandingPage(d).isPresent("privacy-back");
        }, 25);
        run("Halaman 404", d -> go(d, "/tidak-ada"), 25);
    }

    @AfterAll
    static void writeReport() throws Exception {
        Path out = ExplorationReport.write();
        System.out.println("Laporan eksplorasi: " + out.toAbsolutePath());
    }
}
