package id.interviewbantu.qa.explorer;

import com.fasterxml.jackson.databind.ObjectMapper;
import com.fasterxml.jackson.databind.SerializationFeature;
import id.interviewbantu.qa.explorer.ClickRecord.Severity;
import id.interviewbantu.qa.support.TestConfig;
import java.io.IOException;
import java.nio.charset.StandardCharsets;
import java.nio.file.Files;
import java.nio.file.Path;
import java.time.LocalDateTime;
import java.time.format.DateTimeFormatter;
import java.util.ArrayList;
import java.util.Collections;
import java.util.EnumMap;
import java.util.List;
import java.util.Map;

/** Menulis hasil eksplorasi ke target/qa-report/exploration.html dan exploration.json. */
public final class ExplorationReport {
    private ExplorationReport() {}

    private static final List<ClickRecord> ALL = Collections.synchronizedList(new ArrayList<>());

    public static void add(List<ClickRecord> records) {
        ALL.addAll(records);
    }

    public static Path write() throws IOException {
        Path dir = Path.of("target", "qa-report");
        Files.createDirectories(dir);
        List<ClickRecord> records = new ArrayList<>(ALL);

        new ObjectMapper().enable(SerializationFeature.INDENT_OUTPUT).writeValue(dir.resolve("exploration.json").toFile(), records);

        Map<Severity, Integer> count = new EnumMap<>(Severity.class);
        for (Severity s : Severity.values()) count.put(s, 0);
        records.forEach(r -> count.merge(r.severity(), 1, Integer::sum));

        StringBuilder rows = new StringBuilder();
        for (ClickRecord r : records) {
            rows.append("<tr class='").append(r.severity().name().toLowerCase()).append("'>")
                    .append(td(r.scenario())).append(td(r.element())).append(td(r.outcome().label))
                    .append(td(r.detail())).append("<td><span class='sev'>").append(r.severity()).append("</span></td></tr>\n");
        }

        String html = """
                <!doctype html>
                <html lang="id"><head><meta charset="utf-8"><title>Laporan Eksplorasi Pengguna Awam</title>
                <meta name="viewport" content="width=device-width, initial-scale=1">
                <style>
                  body{font-family:system-ui,sans-serif;margin:0;background:#fbf8f3;color:#15132b}
                  header{background:#15132b;color:#fbf8f3;padding:28px 32px}
                  h1{margin:0 0 6px;font-size:26px} header p{margin:0;opacity:.8}
                  main{padding:24px 32px}
                  .cards{display:flex;gap:12px;flex-wrap:wrap;margin-bottom:20px}
                  .card{background:#fff;border:2px solid #15132b;border-radius:16px;padding:14px 18px;min-width:140px}
                  .card b{display:block;font-size:28px}
                  table{width:100%%;border-collapse:collapse;background:#fff;border-radius:12px;overflow:hidden}
                  th,td{padding:9px 12px;border-bottom:1px solid #e8e2d8;text-align:left;font-size:14px;vertical-align:top}
                  th{background:#e7ebff}
                  .sev{font-weight:700;font-size:12px;padding:2px 8px;border-radius:99px;background:#eee}
                  tr.bug .sev{background:#dc2626;color:#fff} tr.warning .sev{background:#ffc93c}
                  tr.info .sev{background:#e7ebff} tr.ok .sev{background:#d4f25a}
                </style></head><body>
                <header><h1>Laporan Eksplorasi "Pengguna Awam"</h1>
                <p>Dibuat %s · browser %s · seed %d · %d klik</p></header>
                <main>
                <div class="cards">
                  <div class="card">BUG<b>%d</b></div><div class="card">WARNING<b>%d</b></div>
                  <div class="card">INFO<b>%d</b></div><div class="card">OK<b>%d</b></div>
                </div>
                <table><thead><tr><th>Skenario</th><th>Elemen yang diklik</th><th>Hasil</th><th>Detail</th><th>Tingkat</th></tr></thead>
                <tbody>
                %s
                </tbody></table></main></body></html>
                """.formatted(
                LocalDateTime.now().format(DateTimeFormatter.ofPattern("yyyy-MM-dd HH:mm")),
                TestConfig.browser(), TestConfig.seed(), records.size(),
                count.get(Severity.BUG), count.get(Severity.WARNING), count.get(Severity.INFO), count.get(Severity.OK),
                rows);
        Path out = dir.resolve("exploration.html");
        Files.writeString(out, html, StandardCharsets.UTF_8);
        return out;
    }

    private static String td(String s) {
        String safe = s == null ? "" : s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;");
        return "<td>" + safe + "</td>";
    }
}
