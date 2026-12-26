package id.interviewbantu.qa.tests;

import static org.assertj.core.api.Assertions.assertThat;

import id.interviewbantu.qa.pages.RoomPage;
import id.interviewbantu.qa.pages.SetupPage;
import id.interviewbantu.qa.support.AppState;
import id.interviewbantu.qa.support.BaseTest;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;

@DisplayName("Wizard persiapan sesi")
class SetupWizardTest extends BaseTest {

    private SetupPage setup() {
        open("/mulai");
        return new SetupPage(driver).waitLoaded();
    }

    @Test
    @DisplayName("Lanjut tanpa memilih tipe menampilkan pesan error dan tetap di langkah 1")
    void typeRequired() {
        SetupPage page = setup().next();
        assertThat(page.step()).isEqualTo(1);
        assertThat(page.errorShown("type")).isTrue();
    }

    @Test
    @DisplayName("Tipe Segera hadir tidak bisa dipilih")
    void comingSoonDisabled() {
        SetupPage page = setup();
        assertThat(page.typeEnabled("technical")).isFalse();
        assertThat(page.typeEnabled("final")).isFalse();
    }

    @Test
    @DisplayName("Posisi wajib diisi minimal 2 huruf, spasi saja tidak diterima")
    void roleValidation() {
        SetupPage page = setup().selectType("behavioral").nextExpecting(2);
        page.role("   ").next();
        assertThat(page.step()).isEqualTo(2);
        assertThat(page.errorShown("role")).isTrue();
        page.role("A").next();
        assertThat(page.step()).isEqualTo(2);
        page.role("QA Engineer").nextExpecting(3);
    }

    @Test
    @DisplayName("Persetujuan wajib dicentang sebelum langkah terakhir")
    void consentRequired() {
        SetupPage page = setup().selectType("screening").nextExpecting(2).role("Data Analyst").nextExpecting(3);
        page.next();
        assertThat(page.step()).isEqualTo(3);
        assertThat(page.errorShown("consent")).isTrue();
        page.consent(true).nextExpecting(4);
    }

    @Test
    @DisplayName("Kembali ke langkah sebelumnya tidak menghapus isian")
    void backKeepsData() {
        SetupPage page = setup().selectType("behavioral").nextExpecting(2).role("UX Writer").nextExpecting(3);
        page.back();
        assertThat(page.roleValue()).isEqualTo("UX Writer");
        page.back();
        assertThat(page.typeSelected("behavioral")).isTrue();
    }

    @Test
    @DisplayName("Tombol Ubah di ringkasan melompat ke langkah yang tepat")
    void editFromReview() {
        SetupPage page = setup().selectType("behavioral").nextExpecting(2).role("Analyst").nextExpecting(3)
                .consent(true).nextExpecting(4);
        page.edit(0);
        assertThat(page.step()).isEqualTo(1);
        page.nextExpecting(2).nextExpecting(3).nextExpecting(4);
        page.edit(1);
        assertThat(page.step()).isEqualTo(2);
    }

    @Test
    @DisplayName("Level dan gaya interviewer bisa dipilih, dan gaya terbawa ke sesi")
    void radiosAndPersona() {
        SetupPage page = setup().selectType("screening").nextExpecting(2).role("Marketing Associate");
        page.level("mid").persona("firm");
        assertThat(page.isChecked("level-mid")).isTrue();
        assertThat(page.isChecked("persona-firm")).isTrue();
        page.nextExpecting(3).consent(true).nextExpecting(4);
        RoomPage room = page.enterRoom().waitLoaded();
        String id = AppState.sessionIdFromUrl(driver);
        assertThat(AppState.session(driver, id).at("/config/persona").asText()).isEqualTo("firm");
        assertThat(AppState.session(driver, id).at("/config/level").asText()).isEqualTo("mid");
        assertThat(room.title()).contains("Marketing Associate");
    }

    @Test
    @DisplayName("Tombol tes mikrofon dan speaker bisa dipakai dengan perangkat palsu")
    void deviceChecks() {
        SetupPage page = setup().selectType("behavioral").nextExpecting(2).role("Engineer").nextExpecting(3);
        driver.findElement(SetupPage.testId("mic-test")).click();
        new org.openqa.selenium.support.ui.WebDriverWait(driver, java.time.Duration.ofSeconds(8))
                .until(d -> d.findElement(SetupPage.testId("mic-test")).getText().matches("(?i).*(hentikan|stop).*"));
        driver.findElement(SetupPage.testId("speaker-test")).click();
        assertNoJsErrors();
        assertThat(page.step()).isEqualTo(3);
    }

    @Test
    @DisplayName("Dengan lowongan, wizard menampilkan rencana dulu sebelum masuk ruang interview")
    void jobPostShowsPlanFirst() {
        SetupPage page = setup().selectType("behavioral").nextExpecting(2).role("Data Analyst")
                .jd("Data Analyst. You will build dashboards in SQL, explain findings to non technical teams, and own weekly reporting.");
        page.nextExpecting(3).consent(true).nextExpecting(4);
        driver.findElement(SetupPage.testId("setup-enter")).click();
        wait.until(d -> page.isVisible("plan-job") || page.isVisible("plan-standard"));
        driver.findElement(SetupPage.testId("plan-back")).click();
        wait.until(d -> page.isVisible("setup-enter"));
        driver.findElement(SetupPage.testId("setup-enter")).click();
        wait.until(d -> page.isVisible("plan-enter"));
        driver.findElement(SetupPage.testId("plan-enter")).click();
        page.waitForPath("/sesi/");
        assertNoJsErrors();
    }

    @Test
    @DisplayName("Server mati saat masuk: pesan muncul, isian tetap ada, dan bisa dicoba lagi")
    void serverDownKeepsForm() {
        SetupPage page = setup().selectType("screening").nextExpecting(2).role("UX Writer").nextExpecting(3).consent(true).nextExpecting(4);
        AppState.cutConnection(driver);
        driver.findElement(SetupPage.testId("setup-enter")).click();
        wait.until(d -> page.isVisible("create-error"));
        assertThat(page.step()).isEqualTo(4);
        assertThat(driver.findElement(org.openqa.selenium.By.tagName("main")).getText()).contains("UX Writer");
        AppState.restoreConnection(driver);
        page.enterRoom().waitLoaded();
    }
}
