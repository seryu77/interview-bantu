package id.interviewbantu.qa.tests;

import static org.assertj.core.api.Assertions.assertThat;

import id.interviewbantu.qa.pages.LandingPage;
import id.interviewbantu.qa.support.AppState;
import id.interviewbantu.qa.support.BaseTest;
import java.time.Duration;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.support.ui.WebDriverWait;

@DisplayName("Adegan pembuka di landing")
class IntroTest extends BaseTest {

    private LandingPage firstVisit() {
        AppState.firstVisit(driver);
        open("/");
        return new LandingPage(driver);
    }

    private void untilStage(LandingPage page, String stage, int seconds) {
        new WebDriverWait(driver, Duration.ofSeconds(seconds), Duration.ofMillis(100)).until(d -> stage.equals(page.introStage()));
    }

    @Test
    @DisplayName("Kunjungan pertama: pintu, lalu film benar-benar diputar, lalu tombol hero siap diklik")
    void playsInOrder() {
        LandingPage page = firstVisit();
        assertThat(page.introStage()).isEqualTo("door");
        untilStage(page, "film", 20);
        // Posisi video harus maju, bukan hanya elemennya yang ada.
        new WebDriverWait(driver, Duration.ofSeconds(5)).until(d -> ((Number) ((JavascriptExecutor) d)
                .executeScript("const v = document.querySelector('[data-testid=hero] video'); return v ? v.currentTime : 0;")).doubleValue() > 0.5);
        untilStage(page, "seated", 25);
        assertThat(page.clickHeroStart().waitLoaded().step()).isEqualTo(1);
    }

    @Test
    @DisplayName("Tombol Lewati langsung menampilkan judul dan tombol mulai")
    void skip() {
        LandingPage page = firstVisit();
        page.skipIntro();
        untilStage(page, "seated", 3);
        assertThat(page.waitLoaded().heroTitle()).containsIgnoringCase("interview");
        assertNoJsErrors();
    }

    @Test
    @DisplayName("Setelah pernah dilihat, pembuka tidak diputar lagi saat halaman dimuat ulang")
    void onlyOnce() {
        firstVisit().skipIntro();
        driver.navigate().refresh();
        assertThat(new LandingPage(driver).waitLoaded().introStage()).isEqualTo("seated");
    }

    @Test
    @DisplayName("Tombol putar ulang memulai lagi adegan pembuka")
    void replay() {
        LandingPage page = firstVisit();
        page.skipIntro();
        untilStage(page, "seated", 3);
        page.replayIntro();
        untilStage(page, "film", 20);
    }

    @Test
    @DisplayName("Kalau film gagal diunduh, user tetap sampai ke hero")
    void filmMissing() {
        AppState.firstVisit(driver);
        // Pindah halaman di dalam app supaya fetch yang dirusak tetap berlaku.
        ((JavascriptExecutor) driver).executeScript(
                "window.fetch = () => Promise.reject(new Error('offline')); document.querySelector('a[href=\"/\"]').click();");
        LandingPage page = new LandingPage(driver);
        new WebDriverWait(driver, Duration.ofSeconds(5)).until(d -> !d.findElements(org.openqa.selenium.By.cssSelector("[data-testid='hero']")).isEmpty());
        untilStage(page, "seated", 5);
        assertThat(page.waitLoaded().heroTitle()).isNotBlank();
    }
}
