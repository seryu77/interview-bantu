package id.interviewbantu.qa.support;

import java.time.Duration;
import org.openqa.selenium.Dimension;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.chrome.ChromeDriver;
import org.openqa.selenium.chrome.ChromeOptions;
import org.openqa.selenium.firefox.FirefoxDriver;
import org.openqa.selenium.firefox.FirefoxOptions;

/**
 * Membuat browser untuk tes. Driver (geckodriver/chromedriver) diunduh otomatis oleh Selenium Manager.
 * Mikrofon dan kamera memakai perangkat palsu, dan suara sintesis dimatikan agar tes tidak berisik
 * dan hasilnya sama di setiap mesin. App otomatis memakai jadwal waktu untuk gerak mulut avatar.
 */
public final class DriverFactory {
    private DriverFactory() {}

    public static final Dimension DESKTOP = new Dimension(1366, 900);
    public static final Dimension PHONE = new Dimension(390, 844);

    public static WebDriver create() {
        WebDriver driver = switch (TestConfig.browser()) {
            case "chrome" -> chrome();
            case "firefox" -> firefox();
            default -> throw new IllegalArgumentException("Browser tidak dikenal: " + TestConfig.browser());
        };
        driver.manage().timeouts().pageLoadTimeout(Duration.ofSeconds(30));
        driver.manage().timeouts().scriptTimeout(Duration.ofSeconds(15));
        driver.manage().window().setSize(DESKTOP);
        return driver;
    }

    private static WebDriver firefox() {
        FirefoxOptions o = new FirefoxOptions();
        if (TestConfig.headless()) o.addArguments("-headless");
        o.addPreference("media.navigator.streams.fake", true);
        o.addPreference("media.navigator.permission.disabled", true);
        o.addPreference("media.webspeech.synth.enabled", false);
        o.addPreference("media.autoplay.default", 0);
        o.addPreference("intl.accept_languages", "id-ID, id, en-US, en");
        return new FirefoxDriver(o);
    }

    private static WebDriver chrome() {
        ChromeOptions o = new ChromeOptions();
        if (TestConfig.headless()) o.addArguments("--headless=new");
        o.addArguments(
                "--use-fake-ui-for-media-stream",
                "--use-fake-device-for-media-stream",
                "--mute-audio",
                "--lang=id-ID",
                "--window-size=1366,900");
        return new ChromeDriver(o);
    }
}
