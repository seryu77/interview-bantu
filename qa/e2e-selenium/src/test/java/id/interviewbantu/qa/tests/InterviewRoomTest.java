package id.interviewbantu.qa.tests;

import static org.assertj.core.api.Assertions.assertThat;

import id.interviewbantu.qa.pages.ReportPage;
import id.interviewbantu.qa.pages.RoomPage;
import id.interviewbantu.qa.support.AppState;
import id.interviewbantu.qa.support.BaseTest;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.openqa.selenium.By;

@DisplayName("Ruang interview")
class InterviewRoomTest extends BaseTest {

    static final String LONG_STAR_ANSWER = "Last semester I led a team of four students on a booking app for our campus. "
            + "Our designer and I disagreed about adding a social feed, because we only had three weeks left. "
            + "I organized a short meeting and showed feedback from 30 students who wanted faster booking. "
            + "We dropped the feed and launched two weeks earlier, and bookings increased by 40 percent. "
            + "I learned to bring data to a disagreement instead of opinions.";

    private RoomPage room(String type, String persona) {
        String id = AppState.seedSession(driver, type, "Product Manager Intern", persona);
        open("/sesi/" + id);
        return new RoomPage(driver).waitLoaded();
    }

    @Test
    @DisplayName("Sesi menampilkan layar menghubungkan, lalu Gembul bicara, lalu giliran user")
    void connectThenSpeakThenListen() {
        RoomPage room = room("behavioral", "friendly");
        assertThat(room.isPresent("room-connecting")).isTrue();
        room.waitForMyTurn();
        assertThat(room.avatarState()).isEqualTo("listening");
        assertThat(room.title()).contains("Product Manager Intern");
        assertNoJsErrors();
    }

    @Test
    @DisplayName("Kirim jawaban kosong menampilkan pesan dan tidak memajukan sesi")
    void emptyAnswer() {
        RoomPage room = room("screening", "friendly").waitForMyTurn();
        room.send();
        assertThat(room.answerErrorShown()).isTrue();
        assertThat(room.isMyTurn()).isTrue();
        assertThat(AppState.countTurns(driver, AppState.sessionIdFromUrl(driver), "user")).isZero();
    }

    @Test
    @DisplayName("Jawaban yang belum menyebut hasil dikejar dengan pertanyaan tentang hasilnya")
    void shortAnswerGetsFollowUp() {
        RoomPage room = room("behavioral", "friendly");
        String id = AppState.sessionIdFromUrl(driver);
        room.answer("I am a student who likes building products and talking to users every week.");
        room.answer("I enjoyed a booking app project.");
        room.answer("We argued once.");
        room.waitForMyTurn();
        var turns = AppState.session(driver, id).get("turns");
        String lastAi = turns.get(turns.size() - 1).get("text").asText();
        assertThat(lastAi).containsIgnoringCase("how did it turn out");
    }

    @Test
    @DisplayName("Ctrl+Enter mengirim jawaban yang diketik")
    void ctrlEnterSends() {
        RoomPage room = room("screening", "firm").waitForMyTurn();
        room.typeAnswer("I am a final year student in information systems and I like data work.").sendWithShortcut();
        new org.openqa.selenium.support.ui.WebDriverWait(driver, java.time.Duration.ofSeconds(10))
                .until(d -> AppState.countTurns(d, AppState.sessionIdFromUrl(d), "user") == 1);
    }

    @Test
    @DisplayName("Tombol kontrol mengubah status dan label aksesibilitasnya")
    void controlsToggle() {
        RoomPage room = room("behavioral", "friendly").waitForMyTurn();
        for (String c : new String[] {"mic", "cam", "sound", "cc", "panel"}) {
            String before = room.controlLabel(c);
            room.control(c);
            assertThat(room.controlLabel(c)).as("label tombol " + c + " berubah").isNotEqualTo(before);
        }
        assertThat(room.transcriptPanelOpen()).isTrue();
        assertThat(room.currentQuestionFromPanel()).isNotBlank();
        room.control("panel");
        new org.openqa.selenium.support.ui.WebDriverWait(driver, java.time.Duration.ofSeconds(3))
                .until(d -> !room.transcriptPanelOpen()); // tunggu animasi tutup panel
        assertNoJsErrors();
    }

    @Test
    @DisplayName("Batal akhiri sesi membuat sesi tetap berjalan")
    void cancelEnd() {
        RoomPage room = room("screening", "friendly").waitForMyTurn();
        room.openEndDialog().cancelEnd();
        assertThat(room.currentPath()).startsWith("/sesi/");
        assertThat(room.isMyTurn()).isTrue();
    }

    @Test
    @DisplayName("Akhiri sesi sebelum menjawab menghasilkan laporan kosong yang jujur")
    void endEarlyEmptyReport() {
        RoomPage room = room("behavioral", "friendly").waitForMyTurn();
        ReportPage report = room.openEndDialog().confirmEnd().waitLoaded();
        assertThat(report.isEmptyReport()).isTrue();
    }

    @Test
    @DisplayName("Interview penuh dengan jawaban diketik sampai laporan muncul otomatis")
    void fullInterviewToReport() {
        RoomPage room = room("behavioral", "friendly");
        String id = AppState.sessionIdFromUrl(driver);
        room.answer("I'm a final year student. I led a campus booking app team and I enjoy turning user problems into features.");
        room.answer("I enjoyed building the booking app because I could talk to students every week and see them use it.");
        for (int i = 0; i < 3; i++) {
            room.answer(LONG_STAR_ANSWER);
        }
        room.answer("No, I don't have any questions. Thank you.");
        ReportPage report = room.waitForReport().waitLoaded();
        assertThat(report.score()).isBetween(1, 100);
        assertThat(report.dimensionIds()).contains("A1", "A2", "A3");
        // Jawaban diketik: kata pengisi, tempo, dan durasi tidak boleh dinilai karena tidak ada suaranya.
        assertThat(report.dimensionIds()).doesNotContain("D2", "D3", "D4");
        assertThat(report.isVisible("unscored")).isTrue();
        report.toggleTranscript();
        assertThat(report.transcriptItems()).isEqualTo(AppState.session(driver, id).get("turns").size());
        assertThat(AppState.session(driver, id).get("endedAt")).isNotNull();
    }

    @Test
    @DisplayName("Sesi yang tidak ada menampilkan pesan dan tombol buat sesi baru")
    void unknownSession() {
        open("/sesi/tidak-ada-sesi-ini");
        wait.until(d -> !d.findElements(By.cssSelector("[data-testid='room-not-found']")).isEmpty());
    }

    @Test
    @DisplayName("Balasan server hilang di jalan: kirim ulang tidak mencatat jawaban dua kali")
    void lostResponseIsResentOnce() {
        RoomPage room = room("screening", "friendly").waitForMyTurn();
        String id = AppState.sessionIdFromUrl(driver);
        AppState.loseResponses(driver);
        room.typeAnswer("I am a final year student and I like working with data and people.").send();
        wait.until(d -> room.isVisible("room-offline"));
        AppState.restoreConnection(driver);
        driver.findElement(RoomPage.testId("room-retry")).click();
        room.waitForMyTurn();
        assertThat(AppState.countTurns(driver, id, "user")).isEqualTo(1);
        assertThat(AppState.countTurns(driver, id, "ai")).isEqualTo(2);
    }
}
