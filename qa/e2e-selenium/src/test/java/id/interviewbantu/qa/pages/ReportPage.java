package id.interviewbantu.qa.pages;

import java.util.List;
import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.support.ui.ExpectedConditions;

public class ReportPage extends BasePage {
    public ReportPage(WebDriver driver) {
        super(driver);
    }

    public ReportPage waitLoaded() {
        wait.until(d -> isPresent("report-score") || isPresent("report-empty") || isPresent("report-not-found"));
        return this;
    }

    /** Skor akhir dibaca dari atribut data-value (teks angka sedang dianimasikan). */
    public int score() {
        return Integer.parseInt(visible("report-score").getAttribute("data-value"));
    }

    public String signal() {
        return text("report-signal");
    }

    public boolean isEmptyReport() {
        return isPresent("report-empty");
    }

    public boolean isNotFound() {
        return isPresent("report-not-found");
    }

    public List<String> dimensionIds() {
        return driver.findElements(By.cssSelector("[data-testid^='dim-']")).stream()
                .map(e -> e.getAttribute("data-testid").substring(4))
                .toList();
    }

    public void openDimension(String id) {
        if (!"true".equals(visible("toggle-" + id).getAttribute("aria-expanded"))) click("toggle-" + id);
        visible("evidence-" + id);
    }

    /** Teks kutipan bukti di satu dimensi yang sedang terbuka, tanpa tanda kutip. */
    public List<String> quotes(String id) {
        return driver.findElements(By.cssSelector("[data-testid='evidence-" + id + "'] q")).stream()
                .map(e -> e.getAttribute("textContent").trim())
                .toList();
    }

    public void toggleTranscript() {
        click("toggle-transcript");
    }

    public int transcriptItems() {
        visible("transcript");
        return driver.findElements(By.cssSelector("[data-testid='transcript'] li")).size();
    }

    public boolean hasDeleteButton() {
        return isPresent("report-delete");
    }

    public void openDelete() {
        click("report-delete");
        visible("delete-dialog");
    }

    public void cancelDelete() {
        click("delete-cancel");
        wait.until(ExpectedConditions.invisibilityOfElementLocated(testId("delete-dialog")));
    }

    public LandingPage confirmDelete() {
        click("delete-confirm");
        wait.until(d -> currentPath().equals("/"));
        return new LandingPage(driver);
    }

    public SetupPage practiceAgain() {
        click("report-again");
        waitForPath("/mulai");
        return new SetupPage(driver);
    }
}
