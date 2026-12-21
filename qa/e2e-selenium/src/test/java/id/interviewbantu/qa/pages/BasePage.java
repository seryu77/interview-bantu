package id.interviewbantu.qa.pages;

import java.time.Duration;
import java.util.List;
import org.openqa.selenium.By;
import org.openqa.selenium.ElementClickInterceptedException;
import org.openqa.selenium.JavascriptExecutor;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;
import org.openqa.selenium.support.ui.ExpectedConditions;
import org.openqa.selenium.support.ui.WebDriverWait;

/** Fungsi bersama Page Object. Selector utama memakai atribut data-testid agar tahan perubahan desain. */
public abstract class BasePage {
    protected final WebDriver driver;
    protected final WebDriverWait wait;

    protected BasePage(WebDriver driver) {
        this.driver = driver;
        this.wait = new WebDriverWait(driver, Duration.ofSeconds(15));
    }

    public static By testId(String id) {
        return By.cssSelector("[data-testid='" + id + "']");
    }

    /** Seperti user: gulir ke elemen dulu (bagian bawah halaman baru muncul saat digulir), lalu tunggu terlihat. */
    protected WebElement visible(By by) {
        WebElement el = wait.until(ExpectedConditions.presenceOfElementLocated(by));
        scrollIntoView(el);
        return wait.until(ExpectedConditions.visibilityOf(el));
    }

    protected WebElement visible(String testId) {
        return visible(testId(testId));
    }

    public boolean isPresent(String testId) {
        return !driver.findElements(testId(testId)).isEmpty();
    }

    public boolean isVisible(String testId) {
        List<WebElement> els = driver.findElements(testId(testId));
        return !els.isEmpty() && els.get(0).isDisplayed();
    }

    /** Klik seperti user: gulir ke elemen, tunggu bisa diklik, lalu klik. Jika tertutup animasi, coba lagi sekali. */
    protected void click(By by) {
        scrollIntoView(wait.until(ExpectedConditions.presenceOfElementLocated(by)));
        WebElement el = wait.until(ExpectedConditions.elementToBeClickable(by));
        try {
            el.click();
        } catch (ElementClickInterceptedException e) {
            sleep(400);
            wait.until(ExpectedConditions.elementToBeClickable(by)).click();
        }
    }

    protected void click(String testId) {
        click(testId(testId));
    }

    protected void scrollIntoView(WebElement el) {
        ((JavascriptExecutor) driver).executeScript("arguments[0].scrollIntoView({block:'center', inline:'center'});", el);
    }

    protected void type(String testId, String text) {
        WebElement el = visible(testId);
        el.clear();
        el.sendKeys(text);
    }

    public String text(String testId) {
        return visible(testId).getText().trim();
    }

    public String currentPath() {
        String url = driver.getCurrentUrl();
        int i = url.indexOf('/', url.indexOf("//") + 2);
        return i < 0 ? "/" : url.substring(i);
    }

    public void waitForPath(String prefix) {
        wait.until(d -> currentPath().startsWith(prefix));
    }

    public String htmlLang() {
        return driver.findElement(By.tagName("html")).getAttribute("lang");
    }

    public void toggleLanguage() {
        click("lang-toggle");
    }

    protected static void sleep(long ms) {
        try {
            Thread.sleep(ms);
        } catch (InterruptedException e) {
            Thread.currentThread().interrupt();
        }
    }
}
