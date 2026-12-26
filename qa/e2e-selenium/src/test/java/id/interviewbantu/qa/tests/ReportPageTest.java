package id.interviewbantu.qa.tests;

import static org.assertj.core.api.Assertions.assertThat;

import id.interviewbantu.qa.pages.LandingPage;
import id.interviewbantu.qa.pages.ReportPage;
import id.interviewbantu.qa.pages.RoomPage;
import id.interviewbantu.qa.support.AppState;
import id.interviewbantu.qa.support.BaseTest;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.openqa.selenium.By;

@DisplayName("Halaman laporan")
class ReportPageTest extends BaseTest {

    @Test
    @DisplayName("Laporan contoh menampilkan skor, sinyal, dimensi, dan transkrip")
    void sampleReport() {
        open("/laporan/contoh");
        ReportPage report = new ReportPage(driver).waitLoaded();
        assertThat(report.score()).isBetween(0, 100);
        assertThat(report.signal()).isNotBlank();
        assertThat(report.dimensionIds()).contains("A1", "A2", "A3", "D1", "D3").doesNotHaveDuplicates();
        report.toggleTranscript();
        assertThat(report.transcriptItems()).isGreaterThanOrEqualTo(14);
        assertNoJsErrors();
    }

    @Test
    @DisplayName("Setiap dimensi bisa dibuka dan kutipannya benar-benar ada di transkrip")
    void evidenceComesFromTranscript() {
        open("/laporan/contoh");
        ReportPage report = new ReportPage(driver).waitLoaded();
        report.toggleTranscript();
        String transcript = driver.findElement(ReportPage.testId("transcript")).getText();
        assertThat(report.dimensionIds()).isNotEmpty();
        int quotes = 0;
        for (String id : report.dimensionIds()) {
            report.openDimension(id);
            for (String quote : report.quotes(id)) {
                assertThat(transcript).as("kutipan untuk " + id).contains(quote);
                quotes++;
            }
        }
        assertThat(quotes).as("laporan punya bukti").isGreaterThan(5);
    }

    @Test
    @DisplayName("Jawaban diwarnai per bagian STAR, dan bagian yang hilang disebutkan")
    void starColors() {
        open("/laporan/contoh");
        new ReportPage(driver).waitLoaded();
        for (String part : new String[] {"situation", "task", "action", "result"}) {
            assertThat(driver.findElements(By.cssSelector("mark[data-star='" + part + "']"))).as(part).isNotEmpty();
        }
        assertThat(driver.findElements(ReportPage.testId("star-missing"))).isNotEmpty();
        assertThat(driver.findElement(ReportPage.testId("report-plan")).getText()).contains("disagreements");
    }

    @Test
    @DisplayName("Laporan sesi yang belum selesai mengarahkan kembali ke sesinya")
    void reportOfUnfinishedSession() {
        String id = AppState.seedSession(driver, "screening", "Analyst", "friendly");
        open("/laporan/" + id);
        wait.until(d -> !d.findElements(ReportPage.testId("report-not-ended")).isEmpty());
        assertThat(driver.findElement(By.cssSelector("main a[href='/sesi/" + id + "']")).isDisplayed()).isTrue();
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
