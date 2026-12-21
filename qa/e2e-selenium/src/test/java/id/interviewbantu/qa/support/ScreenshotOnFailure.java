package id.interviewbantu.qa.support;

import java.io.IOException;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardCopyOption;
import org.junit.jupiter.api.extension.AfterTestExecutionCallback;
import org.junit.jupiter.api.extension.ExtensionContext;
import org.openqa.selenium.OutputType;
import org.openqa.selenium.TakesScreenshot;
import org.openqa.selenium.WebDriver;

/**
 * Mengambil screenshot saat tes gagal, sebelum @AfterEach menutup browser.
 * Hasil: target/screenshots/NamaKelas_namaMethod.png
 */
public class ScreenshotOnFailure implements AfterTestExecutionCallback {
    @Override
    public void afterTestExecution(ExtensionContext ctx) {
        if (ctx.getExecutionException().isEmpty()) return;
        Object instance = ctx.getRequiredTestInstance();
        if (!(instance instanceof BaseTest base)) return;
        WebDriver d = base.driver();
        if (d == null) return;
        try {
            Path dir = Path.of("target", "screenshots");
            Files.createDirectories(dir);
            String name = ctx.getRequiredTestClass().getSimpleName() + "_" + ctx.getRequiredTestMethod().getName()
                    + ctx.getDisplayName().replaceAll("[^A-Za-z0-9]+", "_");
            Path src = ((TakesScreenshot) d).getScreenshotAs(OutputType.FILE).toPath();
            Files.copy(src, dir.resolve(name.substring(0, Math.min(name.length(), 120)) + ".png"), StandardCopyOption.REPLACE_EXISTING);
        } catch (IOException | RuntimeException e) {
            System.err.println("Screenshot gagal: " + e.getMessage());
        }
    }
}
