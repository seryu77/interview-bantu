package id.interviewbantu.qa.tests;

import static org.assertj.core.api.Assertions.assertThat;

import id.interviewbantu.qa.pages.LandingPage;
import id.interviewbantu.qa.pages.ReportPage;
import id.interviewbantu.qa.pages.RoomPage;
import id.interviewbantu.qa.support.AppState;
import id.interviewbantu.qa.support.BaseTest;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

@DisplayName("Halaman laporan")
class ReportPageTest extends BaseTest {

    @Test
    @DisplayName("Laporan contoh menampilkan skor, sinyal, 10 dimensi, dan transkrip")
    void sampleReport() {
        open("/laporan/contoh");
        ReportPage report = new ReportPage(driver).waitLoaded();
        assertThat(report.score()).isBetween(0, 100);
        assertThat(report.signal()).isNotBlank();
        assertThat(report.dimensionIds()).hasSize(10);
        report.toggleTranscript();
        assertThat(report.transcriptItems()).isEqualTo(8);
        assertNoJsErrors();
    }

    @Test
    @DisplayName("Tombol Latihan lagi membuka wizard")
    void practiceAgain() {
        open("/laporan/contoh");
        assertThat(new ReportPage(driver).waitLoaded().practiceAgain().waitLoaded().step()).isEqualTo(1);
    }

    @Test
    @DisplayName("Tombol cetak memanggil dialog cetak browser")
    void printButton() {
        open("/laporan/contoh");
        new ReportPage(driver).waitLoaded();
        ((org.openqa.selenium.JavascriptExecutor) driver).executeScript("window.__printed = 0; window.print = () => window.__printed++;");
        driver.findElement(ReportPage.testId("report-print")).click();
        Object printed = ((org.openqa.selenium.JavascriptExecutor) driver).executeScript("return window.__printed;");
        assertThat(((Number) printed).intValue()).isEqualTo(1);
    }

    @Test
    @DisplayName("Hapus sesi: batal tidak menghapus, konfirmasi menghapus dan menampilkan notifikasi")
    void deleteFlow() {
        String id = AppState.seedSession(driver, "screening", "Analyst", "friendly");
        open("/sesi/" + id);
        ReportPage report = new RoomPage(driver).waitLoaded().waitForMyTurn().openEndDialog().confirmEnd().waitLoaded();
        report.openDelete();
        report.cancelDelete();
        assertThat(AppState.session(driver, id)).isNotNull();
        report.openDelete();
        LandingPage landing = report.confirmDelete();
        assertThat(landing.isVisible("toast")).isTrue();
        assertThat(AppState.session(driver, id)).isNull();
    }

    @Test
    @DisplayName("Laporan yang tidak ada menampilkan pesan, bukan halaman kosong")
    void unknownReport() {
        open("/laporan/s-tidak-ada");
        assertThat(new ReportPage(driver).waitLoaded().isNotFound()).isTrue();
    }
}
