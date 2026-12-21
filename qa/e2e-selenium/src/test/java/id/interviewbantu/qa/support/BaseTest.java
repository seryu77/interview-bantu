package id.interviewbantu.qa.support;

import static org.assertj.core.api.Assertions.assertThat;

import java.time.Duration;
import java.util.List;
import org.junit.jupiter.api.AfterEach;
import org.junit.jupiter.api.BeforeEach;
import org.junit.jupiter.api.extension.ExtendWith;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.support.ui.WebDriverWait;

/** Dasar semua tes: satu browser bersih per tes, screenshot otomatis saat gagal. */
@ExtendWith(ScreenshotOnFailure.class)
public abstract class BaseTest {
    protected WebDriver driver;
    protected WebDriverWait wait;

    /** Bahasa UI awal. Tes boleh menimpa. */
    protected String uiLang() {
        return "id";
    }

    @BeforeEach
    void openBrowser() {
        driver = DriverFactory.create();
        wait = new WebDriverWait(driver, Duration.ofSeconds(15));
        driver.get(TestConfig.baseUrl() + "/privasi");
        AppState.reset(driver, uiLang());
    }

    @AfterEach
    void closeBrowser() {
        if (driver != null) driver.quit();
    }

    public WebDriver driver() {
        return driver;
    }

    /** Buka path app lalu pasang penangkap error JS. */
    protected void open(String path) {
        driver.get(TestConfig.baseUrl() + path);
        BrowserErrors.install(driver);
    }

    protected void assertNoJsErrors() {
        List<String> errors = BrowserErrors.drain(driver);
        assertThat(errors).as("error JavaScript di halaman").isEmpty();
    }
}
