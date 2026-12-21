package id.interviewbantu.qa.pages;

import org.openqa.selenium.By;
import org.openqa.selenium.WebDriver;
import org.openqa.selenium.WebElement;

/** Wizard 4 langkah: Tipe, Detail, Perangkat, Mulai. */
public class SetupPage extends BasePage {
    public SetupPage(WebDriver driver) {
        super(driver);
    }

    public SetupPage waitLoaded() {
        visible("setup-progress");
        return this;
    }

    /** Angka langkah saat ini (1 sampai 4), dibaca dari teks "Langkah n dari 4" / "Step n of 4". */
    public int step() {
        String t = text("setup-progress").replaceAll("[^0-9 ]", " ").trim();
        return Integer.parseInt(t.split("\\s+")[0]);
    }

    private void waitStep(int n) {
        wait.until(d -> step() == n);
        sleep(350); // animasi pergantian langkah
    }

    public SetupPage selectType(String type) {
        click("setup-type-" + type);
        return this;
    }

    public boolean typeSelected(String type) {
        return "true".equals(visible("setup-type-" + type).getAttribute("aria-checked"));
    }

    public boolean typeEnabled(String type) {
        return visible("setup-type-" + type).isEnabled();
    }

    public SetupPage next() {
        click("setup-next");
        sleep(350);
        return this;
    }

    public SetupPage nextExpecting(int stepAfter) {
        click("setup-next");
        waitStep(stepAfter);
        return this;
    }

    public SetupPage back() {
        int before = step();
        click("setup-back");
        waitStep(before - 1);
        return this;
    }

    public SetupPage role(String role) {
        type("input-role", role);
        return this;
    }

    public String roleValue() {
        return visible("input-role").getAttribute("value");
    }

    public SetupPage jd(String jd) {
        type("input-jd", jd);
        return this;
    }

    public SetupPage level(String level) {
        clickLabelFor("level-" + level);
        return this;
    }

    public SetupPage persona(String persona) {
        clickLabelFor("persona-" + persona);
        return this;
    }

    /** Radio level disembunyikan secara visual, user mengklik label yang membungkusnya. */
    private void clickLabelFor(String inputTestId) {
        WebElement input = driver.findElement(testId(inputTestId));
        WebElement label = input.findElement(By.xpath("./ancestor::label[1]"));
        scrollIntoView(label);
        label.click();
    }

    public boolean isChecked(String inputTestId) {
        return driver.findElement(testId(inputTestId)).isSelected();
    }

    public SetupPage consent(boolean on) {
        WebElement box = visible("consent");
        if (box.isSelected() != on) click("consent");
        return this;
    }

    public boolean errorShown(String which) {
        return isVisible("error-" + which) || (which.equals("role") && !driver.findElements(By.id("role-error")).isEmpty());
    }

    public SetupPage edit(int targetStepIndex) {
        click("edit-" + targetStepIndex);
        waitStep(targetStepIndex + 1);
        return this;
    }

    public RoomPage enterRoom() {
        click("setup-enter");
        waitForPath("/sesi/");
        return new RoomPage(driver);
    }

    /** Jalur cepat lengkap dari langkah 1 sampai masuk ruang interview. */
    public RoomPage completeWith(String type, String role, String persona) {
        waitLoaded();
        selectType(type).nextExpecting(2);
        role(role).persona(persona).nextExpecting(3);
        consent(true).nextExpecting(4);
        return enterRoom();
    }
}
