package id.interviewbantu.qa.pages;

import java.time.Duration;
import org.openqa.selenium.By;
import org.openqa.selenium.Keys;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;

/** Ruang interview (tampilan video call). */
public class RoomPage extends BasePage {
    public RoomPage(WebDriver driver) {
        super(driver);
    }

    private WebDriverWait longWait() {
        return new WebDriverWait(driver, Duration.ofSeconds(60));
    }

    public RoomPage waitLoaded() {
        visible("ctrl-end");
        return this;
    }

    /** Tahap saat ini: ai, user, thinking, atau kosong saat menghubungkan. */
    public String stage() {
        var els = driver.findElements(testId("room-status"));
        return els.isEmpty() ? "" : els.get(0).getAttribute("data-stage");
    }

    public String avatarState() {
        return driver.findElement(By.cssSelector("[data-testid^='avatar-'][data-state]")).getAttribute("data-state");
    }

    /** Tunggu sampai giliran user menjawab (kotak jawaban muncul). */
    public RoomPage waitForMyTurn() {
        longWait().until(ExpectedConditions.visibilityOfElementLocated(testId("answer-dock")));
        sleep(250);
        return this;
    }

    public boolean isMyTurn() {
        return isVisible("answer-dock");
    }

    public RoomPage typeAnswer(String text) {
        WebElement box = visible("answer-input");
        box.clear();
        box.sendKeys(text);
        return this;
    }

    public RoomPage send() {
        click("send-answer");
        return this;
    }

    public RoomPage sendWithShortcut() {
        visible("answer-input").sendKeys(Keys.chord(Keys.CONTROL, Keys.ENTER));
        return this;
    }

    /** Ketik dan kirim, lalu tunggu kotak jawaban hilang (AI mulai memproses). */
    public RoomPage answer(String text) {
        waitForMyTurn();
        typeAnswer(text).send();
        longWait().until(ExpectedConditions.invisibilityOfElementLocated(testId("answer-dock")));
        return this;
    }

    public boolean answerErrorShown() {
        return isVisible("answer-error");
    }

    public void control(String name) {
        click("ctrl-" + name);
    }

    public String controlLabel(String name) {
        return visible("ctrl-" + name).getAttribute("aria-label");
    }

    public String controlPressed(String name) {
        return visible("ctrl-" + name).getAttribute("aria-pressed");
    }

    public boolean transcriptPanelOpen() {
        return isVisible("transcript-panel");
    }

    public String title() {
        return text("room-title");
    }

    public String timer() {
        return text("room-timer");
    }

    public RoomPage openEndDialog() {
        control("end");
        visible("end-dialog");
        return this;
    }

    public boolean endDialogOpen() {
        return isVisible("end-dialog");
    }

    public RoomPage cancelEnd() {
        click("end-cancel");
        wait.until(ExpectedConditions.invisibilityOfElementLocated(testId("end-dialog")));
        return this;
    }

    public ReportPage confirmEnd() {
        click("end-confirm");
        waitForPath("/laporan/");
        return new ReportPage(driver);
    }

    /** Tunggu sesi selesai sendiri lalu pindah ke laporan. */
    public ReportPage waitForReport() {
        longWait().until(d -> currentPath().startsWith("/laporan/"));
        return new ReportPage(driver);
    }

    public String currentQuestionFromPanel() {
        return visible(By.cssSelector("[data-testid='transcript-panel'] p")).getText();
    }
}
