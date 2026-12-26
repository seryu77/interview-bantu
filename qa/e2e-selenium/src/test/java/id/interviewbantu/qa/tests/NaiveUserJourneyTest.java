package id.interviewbantu.qa.tests;

import static org.assertj.core.api.Assertions.assertThat;

import id.interviewbantu.qa.pages.LandingPage;
import id.interviewbantu.qa.pages.RoomPage;
import id.interviewbantu.qa.pages.SetupPage;
import id.interviewbantu.qa.support.AppState;
import id.interviewbantu.qa.support.BaseTest;
import java.time.Duration;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.openqa.selenium.By;
import org.openqa.selenium.Keys;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.interactions.Actions;
import org.openqa.selenium.support.ui.WebDriverWait;

/**
 * Skenario dari sudut pandang pengguna awam: tidak membaca petunjuk, menekan tombol berkali-kali,
 * memakai tombol Back browser, me-refresh di tengah jalan, dan mengetik isian yang aneh.
 * Setiap tes adalah cerita pendek yang bisa dibaca oleh orang non-teknis.
 */
@DisplayName("Skenario pengguna awam")
class NaiveUserJourneyTest extends BaseTest {

    private WebDriverWait waitSec(int s) {
        return new WebDriverWait(driver, Duration.ofSeconds(s));
    }

    private RoomPage seededRoom() {
        String id = AppState.seedSession(driver, "behavioral", "Content Writer", "friendly");
        open("/sesi/" + id);
        return new RoomPage(driver).waitLoaded();
    }

    @Test
    @DisplayName("Rina menekan Lanjut lima kali tanpa mengisi apa pun")
    void spamsNext() {
        open("/mulai");
        SetupPage page = new SetupPage(driver).waitLoaded();
        for (int i = 0; i < 5; i++) page.next();
        assertThat(page.step()).isEqualTo(1);
        assertThat(page.errorShown("type")).isTrue();
        assertNoJsErrors();
    }

    @Test
    @DisplayName("Budi mengetik posisi sangat panjang dengan emoji dan simbol")
    void weirdRoleInput() {
        open("/mulai");
        SetupPage page = new SetupPage(driver).waitLoaded().selectType("screening").nextExpecting(2);
        String weird = "Senior <script>alert(1)</script> Engineer 🚀 ".repeat(5);
        page.role(weird);
        assertThat(page.roleValue().length()).as("kolom posisi dibatasi 80 karakter").isLessThanOrEqualTo(80);
        page.nextExpecting(3).consent(true).nextExpecting(4);
        RoomPage room = page.enterRoom().waitLoaded();
        // React menampilkan teks apa adanya: tag script terlihat sebagai teks, tidak dijalankan (tidak ada alert).
        assertThat(room.title()).contains("<script>");
        assertNoJsErrors();
    }

    @Test
    @DisplayName("Sari mengganti bahasa di tengah wizard, isian dan langkahnya tidak hilang")
    void switchLanguageMidWizard() {
        open("/mulai");
        SetupPage page = new SetupPage(driver).waitLoaded().selectType("behavioral").nextExpecting(2).role("Barista Lead");
        page.toggleLanguage();
        waitSec(5).until(d -> "en".equals(page.htmlLang()));
        assertThat(page.step()).isEqualTo(2);
        assertThat(page.roleValue()).isEqualTo("Barista Lead");
        assertThat(driver.findElement(By.cssSelector("label[for='role']")).getText()).containsIgnoringCase("position");
    }

    @Test
    @DisplayName("Dodi menekan Kirim jawaban dua kali dengan cepat, jawaban hanya tercatat sekali")
    void doubleClickSend() {
        RoomPage room = seededRoom().waitForMyTurn();
        String id = AppState.sessionIdFromUrl(driver);
        room.typeAnswer("I am a final year student and I like writing about technology for young readers.");
        WebElement send = driver.findElement(RoomPage.testId("send-answer"));
        new Actions(driver).doubleClick(send).perform();
        waitSec(8).until(d -> AppState.countTurns(d, id, "user") >= 1);
        try {
            Thread.sleep(1500);
        } catch (InterruptedException ignored) {
            Thread.currentThread().interrupt();
        }
        assertThat(AppState.countTurns(driver, id, "user")).isEqualTo(1);
    }

    @Test
    @DisplayName("Tari me-refresh halaman saat interview berjalan, pertanyaan pembuka tidak terulang dua kali")
    void refreshMidInterview() {
        RoomPage room = seededRoom();
        String id = AppState.sessionIdFromUrl(driver);
        room.answer("I'm a student who writes for the campus magazine and I manage its social media account.");
        room.waitForMyTurn();
        int aiBefore = AppState.countTurns(driver, id, "ai");
        driver.navigate().refresh();
        new RoomPage(driver).waitLoaded().waitForMyTurn();
        var turns = AppState.session(driver, id).get("turns");
        long openers = 0;
        for (var t : turns) if (t.get("text").asText().contains("tell me a little about yourself")) openers++;
        assertThat(openers).as("pertanyaan pembuka tercatat sekali saja").isEqualTo(1);
        assertThat(AppState.countTurns(driver, id, "ai")).isGreaterThanOrEqualTo(aiBefore);
    }

    @Test
    @DisplayName("Joko menekan Back browser di tengah interview lalu Forward lagi")
    void backAndForward() {
        open("/");
        new LandingPage(driver).waitLoaded();
        String id = AppState.seedSession(driver, "screening", "Sales", "friendly");
        open("/sesi/" + id);
        RoomPage room = new RoomPage(driver).waitLoaded();
        room.answer("I'm a fresh graduate in management and I worked part time in retail sales for two years.");
        driver.navigate().back();
        new LandingPage(driver).waitLoaded();
        driver.navigate().forward();
        new RoomPage(driver).waitLoaded().waitForMyTurn();
        var turns = AppState.session(driver, id).get("turns");
        long openers = 0;
        for (var t : turns) if (t.get("text").asText().contains("about yourself")) openers++;
        assertThat(openers).as("kembali ke sesi tidak mengulang pembukaan").isEqualTo(1);
    }

    @Test
    @DisplayName("Lina menekan semua tombol kontrol saat Gembul masih bicara, sesi tetap lanjut")
    void mashControlsWhileAiSpeaks() {
        RoomPage room = seededRoom();
        waitSec(15).until(d -> "ai".equals(room.stage()));
        for (String c : new String[] {"mic", "cam", "sound", "cc", "panel", "mic", "cc", "sound"}) room.control(c);
        room.waitForMyTurn();
        assertThat(room.isMyTurn()).isTrue();
        assertNoJsErrors();
    }

    @Test
    @DisplayName("Andi membuka dialog akhiri sesi lalu menekan Escape, sesi tetap berjalan")
    void escapeClosesEndDialog() {
        RoomPage room = seededRoom().waitForMyTurn();
        room.openEndDialog();
        driver.findElement(By.tagName("body")).sendKeys(Keys.ESCAPE);
        waitSec(3).until(d -> !room.endDialogOpen());
        assertThat(room.currentPath()).startsWith("/sesi/");
    }

    @Test
    @DisplayName("Wati mengklik area gelap di luar dialog untuk menutupnya")
    void clickOutsideClosesDialog() {
        RoomPage room = seededRoom().waitForMyTurn();
        room.openEndDialog();
        new Actions(driver).moveToLocation(10, 10).click().perform();
        waitSec(3).until(d -> !room.endDialogOpen());
        assertThat(room.isMyTurn()).isTrue();
    }

    @Test
    @DisplayName("Eko mengetik alamat acak, lalu menemukan jalan pulang lewat tombol di halaman 404")
    void randomUrl() {
        open("/halaman/yang/tidak/ada");
        assertThat(driver.findElement(By.cssSelector("[data-testid='not-found']")).isDisplayed()).isTrue();
        driver.findElement(By.cssSelector("[data-testid='not-found-home']")).click();
        assertThat(new LandingPage(driver).waitLoaded().currentPath()).isEqualTo("/");
    }

    @Test
    @DisplayName("Fajar hanya memakai keyboard: Tab ke tombol mulai lalu Enter")
    void keyboardOnly() {
        open("/");
        new LandingPage(driver).waitLoaded();
        WebElement body = driver.findElement(By.tagName("body"));
        body.sendKeys(Keys.TAB);
        String first = driver.switchTo().activeElement().getText();
        assertThat(first).as("elemen fokus pertama adalah link lewati ke konten").containsIgnoringCase("konten");
        boolean reached = false;
        for (int i = 0; i < 15 && !reached; i++) {
            WebElement active = driver.switchTo().activeElement();
            if ("hero-start".equals(active.getAttribute("data-testid"))) {
                reached = true;
                active.sendKeys(Keys.ENTER);
            } else {
                active.sendKeys(Keys.TAB);
            }
        }
        assertThat(reached).as("tombol CTA hero bisa dicapai dengan Tab").isTrue();
        new SetupPage(driver).waitForPath("/mulai");
    }

    @Test
    @DisplayName("Gita menghapus sesinya lalu menekan Back, data sesi tidak muncul lagi")
    void deleteThenBack() {
        String id = AppState.seedSession(driver, "screening", "Admin", "friendly");
        open("/sesi/" + id);
        var report = new RoomPage(driver).waitLoaded().waitForMyTurn().openEndDialog().confirmEnd().waitLoaded();
        report.openDelete();
        report.confirmDelete();
        new WebDriverWait(driver, Duration.ofSeconds(10)).until(d -> !d.getCurrentUrl().contains(id));
        assertThat(AppState.session(driver, id)).as("sesi hilang dari server").isNull();
        // Ruang dan laporan saling mengganti di riwayat browser, jadi Back tidak boleh sampai ke sesi itu.
        driver.navigate().back();
        assertThat(driver.getCurrentUrl()).doesNotContain(id);
        // Alamat lama yang dibuka langsung pun harus menyatakan sesi tidak ada.
        for (String path : new String[] {"/sesi/", "/laporan/"}) {
            open(path + id);
            new WebDriverWait(driver, Duration.ofSeconds(10)).until(d ->
                    !d.findElements(By.cssSelector("[data-testid='room-not-found'],[data-testid='report-not-found']")).isEmpty());
        }
        assertThat(driver.findElements(By.cssSelector("[data-testid='report-score']"))).isEmpty();
    }
}
