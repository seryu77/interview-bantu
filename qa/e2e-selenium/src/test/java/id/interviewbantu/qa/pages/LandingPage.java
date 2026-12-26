package id.interviewbantu.qa.pages;

import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;

public class LandingPage extends BasePage {
    public LandingPage(WebDriver driver) {
        super(driver);
    }

    public LandingPage waitLoaded() {
        visible("hero-start");
        return this;
    }

    /** Tahap adegan pembuka: door, film, atau seated. */
    public String introStage() {
        return driver.findElement(By.cssSelector("[data-testid='hero']")).getAttribute("data-stage");
    }

    public void skipIntro() {
        click("intro-skip");
    }

    public void replayIntro() {
        click("intro-replay");
    }

    public String heroTitle() {
        return visible(By.cssSelector("h1")).getText().replaceAll("\\s+", " ").trim();
    }

    public SetupPage clickHeroStart() {
        click("hero-start");
        waitForPath("/mulai");
        return new SetupPage(driver);
    }

    public SetupPage clickNavStart() {
        click("nav-start");
        waitForPath("/mulai");
        return new SetupPage(driver);
    }

    public ReportPage clickSampleReport() {
        click("hero-sample");
        waitForPath("/laporan/contoh");
        return new ReportPage(driver);
    }

    public void clickNav(String id) {
        click("nav-" + id);
    }

    public void clickTypeCard(String type) {
        click("type-card-" + type);
    }

    public boolean typeCardIsLink(String type) {
        WebElement el = visible("type-card-" + type);
        return "a".equalsIgnoreCase(el.getTagName());
    }

    public void toggleFaq(int i) {
        click("faq-" + i);
    }

    public boolean faqExpanded(int i) {
        return "true".equals(visible("faq-" + i).getAttribute("aria-expanded"));
    }

    public void openMobileMenu() {
        click("nav-menu");
        visible(By.id("mobile-nav"));
    }

    public boolean sectionInViewport(String id) {
        Object r = ((org.openqa.selenium.JavascriptExecutor) driver).executeScript(
                "const r = document.getElementById(arguments[0]).getBoundingClientRect(); return r.top < window.innerHeight && r.bottom > 0;", id);
        return Boolean.TRUE.equals(r);
    }
}
