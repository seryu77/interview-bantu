package id.interviewbantu.qa.tests;

import static org.assertj.core.api.Assertions.assertThat;

import id.interviewbantu.qa.pages.LandingPage;
import id.interviewbantu.qa.pages.ReportPage;
import id.interviewbantu.qa.pages.SetupPage;
import id.interviewbantu.qa.support.BaseTest;
import id.interviewbantu.qa.support.DriverFactory;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

@DisplayName("Halaman landing")
class LandingPageTest extends BaseTest {

    private LandingPage landing() {
        open("/");
        return new LandingPage(driver).waitLoaded();
    }

    @Test
    @DisplayName("Judul hero tampil dan tidak ada error JavaScript saat dibuka")
    void heroLoads() {
        LandingPage page = landing();
        assertThat(page.heroTitle()).containsIgnoringCase("interview");
        assertThat(driver.getTitle()).contains("InterviewBantu");
        assertNoJsErrors();
    }

    @Test
    @DisplayName("Tombol CTA hero membuka wizard di langkah 1")
    void heroCtaOpensSetup() {
        SetupPage setup = landing().clickHeroStart().waitLoaded();
        assertThat(setup.step()).isEqualTo(1);
    }

    @Test
    @DisplayName("Tombol Mulai latihan di header membuka wizard")
    void navCtaOpensSetup() {
        assertThat(landing().clickNavStart().waitLoaded().step()).isEqualTo(1);
    }

    @Test
    @DisplayName("Link contoh laporan menampilkan laporan contoh tanpa tombol hapus")
    void sampleReport() {
        ReportPage report = landing().clickSampleReport().waitLoaded();
        assertThat(report.score()).isBetween(0, 100);
        assertThat(report.hasDeleteButton()).isFalse();
    }

    @ParameterizedTest(name = "Menu \"{0}\" menggulir ke bagian #{0}")
    @ValueSource(strings = {"how", "types", "scoring", "faq"})
    void navAnchorsScroll(String nav) {
        String section = switch (nav) {
            case "how" -> "cara-kerja";
            case "types" -> "tipe";
            case "scoring" -> "penilaian";
            default -> "faq";
        };
        LandingPage page = landing();
        page.clickNav(nav);
        new org.openqa.selenium.support.ui.WebDriverWait(driver, java.time.Duration.ofSeconds(5))
                .until(d -> page.sectionInViewport(section));
        assertThat(page.sectionInViewport(section)).isTrue();
    }

    @Test
    @DisplayName("Kartu tipe yang tersedia membawa tipe itu ke wizard")
    void availableTypeCardPreselects() {
        LandingPage page = landing();
        page.clickTypeCard("screening");
        SetupPage setup = new SetupPage(driver).waitLoaded();
        assertThat(setup.typeSelected("screening")).isTrue();
    }

    @Test
    @DisplayName("Kartu tipe Segera hadir bukan link")
    void comingSoonCardsAreNotLinks() {
        LandingPage page = landing();
        assertThat(page.typeCardIsLink("technical")).isFalse();
        assertThat(page.typeCardIsLink("final")).isFalse();
        assertThat(page.typeCardIsLink("behavioral")).isTrue();
    }

    @Test
    @DisplayName("FAQ bisa dibuka dan ditutup")
    void faqAccordion() {
        LandingPage page = landing();
        assertThat(page.faqExpanded(0)).isTrue();
        page.toggleFaq(0);
        assertThat(page.faqExpanded(0)).isFalse();
        page.toggleFaq(2);
        assertThat(page.faqExpanded(2)).isTrue();
    }

    @Test
    @DisplayName("Ganti bahasa ke English lalu kembali ke Indonesia, pilihan tersimpan setelah reload")
    void languageToggle() {
        LandingPage page = landing();
        String idTitle = page.heroTitle();
        page.toggleLanguage();
        new org.openqa.selenium.support.ui.WebDriverWait(driver, java.time.Duration.ofSeconds(5)).until(d -> "en".equals(page.htmlLang()));
        String enTitle = page.heroTitle();
        assertThat(enTitle).isNotEqualTo(idTitle).containsIgnoringCase("practice");
        driver.navigate().refresh();
        assertThat(new LandingPage(driver).waitLoaded().heroTitle()).isEqualTo(enTitle);
        new LandingPage(driver).toggleLanguage();
        assertThat(new LandingPage(driver).waitLoaded().htmlLang()).isEqualTo("id");
    }

    @Test
    @DisplayName("Di layar HP, menu hamburger terbuka dan berisi tombol mulai")
    void mobileMenu() {
        driver.manage().window().setSize(DriverFactory.PHONE);
        LandingPage page = landing();
        page.openMobileMenu();
        // Tunggu animasi buka menu selesai, lalu tombol mulai harus terlihat di dalam menu.
        new org.openqa.selenium.support.ui.WebDriverWait(driver, java.time.Duration.ofSeconds(5))
                .until(d -> d.findElement(org.openqa.selenium.By.id("mobile-nav")).getText().contains("Mulai latihan"));
        Object overflow = ((org.openqa.selenium.JavascriptExecutor) driver)
                .executeScript("return document.documentElement.scrollWidth > document.documentElement.clientWidth;");
        assertThat(overflow).as("halaman tidak boleh bisa digeser ke samping").isEqualTo(false);
    }
}
