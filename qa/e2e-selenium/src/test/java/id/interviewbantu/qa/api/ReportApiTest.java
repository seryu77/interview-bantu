package id.interviewbantu.qa.api;

import static io.restassured.module.jsv.JsonSchemaValidator.matchesJsonSchemaInClasspath;
import static java.util.Map.entry;
import static org.assertj.core.api.Assertions.assertThat;
import static org.assertj.core.api.Assertions.within;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.nullValue;

import io.restassured.path.json.JsonPath;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Order;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.CsvSource;

@Order(14)
@DisplayName("API: laporan penilaian")
class ReportApiTest extends ApiTestBase {

    private String finishedInterview(String type, String answer) {
        String id = api.createId(type, "friendly");
        api.start(id);
        api.answerUntilDone(id, answer, 14);
        return id;
    }

    @Test
    @DisplayName("Laporan sesuai kontrak JSON dan memakai rubrik yang berversi")
    void reportMatchesContract() {
        String id = finishedInterview("behavioral", Answers.STAR);
        api.awaitReport(id).then()
                .statusCode(200)
                .body(matchesJsonSchemaInClasspath("schemas/report.schema.json"));
        JsonPath r = api.awaitReport(id).jsonPath();
        assertThat(r.getString("rubric_version")).isEqualTo("1.0-draft");
        assertThat(r.getList("dimensions.id", String.class))
                .as("dimensi behavioral dari rubrik v1")
                .containsExactly("A1", "A2", "A3", "A5", "A6", "A7", "A8", "A9",
                        "D1", "D2", "D3", "D4", "D5", "N1", "N2", "N3");
    }

    @Test
    @DisplayName("Semua bobot, termasuk kelompok delivery, sama dengan packages/rubric/rubric.v1.yaml (sumber kebenaran tunggal)")
    void weightsFollowRubric() {
        Map<String, Double> behavioral = Map.ofEntries(
                entry("A1", 8.0), entry("A2", 18.0), entry("A3", 18.0), entry("A5", 5.0), entry("A6", 8.0),
                entry("A7", 3.0), entry("A8", 10.0), entry("A9", 12.0),
                entry("D1", 2.6), entry("D2", 2.6), entry("D3", 2.6), entry("D4", 2.6), entry("D5", 2.6));
        JsonPath r = api.awaitReport(finishedInterview("behavioral", Answers.STAR)).jsonPath();
        behavioral.forEach((dim, w) -> assertThat(r.getFloat("dimensions.find { it.id == '" + dim + "' }.weight"))
                .as("bobot %s", dim).isEqualTo(w.floatValue()));
        double applied = r.getList("dimensions.applied_weight", Float.class).stream()
                .mapToDouble(Float::doubleValue).sum();
        assertThat(applied).as("bobot terpakai dinormalisasi ulang").isCloseTo(100, within(0.1));
    }

    @Test
    @DisplayName("Dimensi tanpa bukti kosong beserta alasannya, tidak diberi nilai bawaan")
    void missingDimensionsAreNull() {
        String id = api.createId("behavioral", "friendly");
        api.start(id);
        api.answer(id, Answers.STAR);
        api.end(id);
        api.awaitReport(id).then()
                .body("dimensions.find { it.id == 'D3' }.score", nullValue())
                .body("dimensions.find { it.id == 'D3' }.na_reason", equalTo("typed_answer"))
                .body("dimensions.find { it.id == 'A6' }.na_reason", equalTo("no_job_description"))
                .body("dimensions.find { it.id == 'N1' }.na_reason", equalTo("not_measured"));
    }

    @Test
    @DisplayName("Posisi kutipan dan warna STAR menunjuk tepat ke teks jawaban, tanpa tumpang tindih")
    void offsetsPointIntoTheAnswer() {
        String id = api.createId("behavioral", "friendly");
        api.start(id);
        String text = "\uD83D\uDE0A " + Answers.STAR; // emoji memakai dua satuan UTF-16, sama seperti di JS
        api.answer(id, text);
        api.end(id);
        JsonPath r = api.awaitReport(id).jsonPath();
        assertThat(r.getString("answer_details[0].text")).isEqualTo(text);
        List<Map<String, Object>> quotes = r.getList("answer_details[0].scores.quotes.flatten()");
        assertThat(quotes).isNotEmpty().allSatisfy(q ->
                assertThat(text.substring((int) q.get("start"), (int) q.get("end"))).isEqualTo(q.get("text")));
        List<Map<String, Object>> star = r.getList("answer_details[0].star");
        assertThat(star).extracting(x -> x.get("label")).contains("situation", "action", "result");
        int end = 0;
        for (Map<String, Object> x : star) {
            assertThat((int) x.get("start")).isGreaterThanOrEqualTo(end);
            end = (int) x.get("end");
        }
        assertThat(end).isLessThanOrEqualTo(text.length());
    }

    @ParameterizedTest(name = "{0}")
    @CsvSource({
            "keyword_list, 'Leadership teamwork STAR situation task action result decided led increased 40 percent learned synergy impact'",
            "gibberish, 'asdkj qwe lkjasd oiqwe zmxnc blorp flarn asdlkj qweoiu plk mnbv zxoi'"})
    @DisplayName("Kata kunci atau ketikan acak tidak bisa mencurangi skor")
    void junkScoresZero(String kind, String text) {
        JsonPath r = api.awaitReport(finishedInterview("behavioral", text)).jsonPath();
        assertThat(r.getInt("score")).isLessThanOrEqualTo(5);
        assertThat(r.getString("signal")).isEqualTo("strongNo");
        assertThat(r.getString("answer_details[2].kind")).isEqualTo(kind);
    }

    @Test
    @DisplayName("Setiap kutipan bukti benar-benar ada di jawaban user (tidak dikarang)")
    void evidenceIsQuotedFromTranscript() {
        String id = finishedInterview("behavioral", Answers.STAR);
        List<String> answers = api.transcript(id).jsonPath()
                .getList("turns.findAll { it.speaker == 'user' }.text", String.class);
        List<String> evidence = api.awaitReport(id).jsonPath()
                .getList("dimensions.evidence.flatten().text", String.class);
        assertThat(evidence).isNotEmpty();
        assertThat(evidence).allSatisfy(e -> assertThat(answers).anyMatch(a -> a.contains(e)));
    }

    @Test
    @DisplayName("Jawaban STAR lengkap mendapat skor lebih tinggi dari jawaban asal-asalan")
    void betterAnswersScoreHigher() {
        int strong = api.awaitReport(finishedInterview("behavioral", Answers.STAR)).path("score");
        int weak = api.awaitReport(finishedInterview("behavioral", Answers.SHORT)).path("score");
        assertThat(strong).isGreaterThan(weak);
        assertThat(strong).isBetween(60, 100);
        assertThat(weak).isLessThan(40);
    }

    @Test
    @DisplayName("Kecepatan bicara (WPM) dihitung dari jawaban suara, kosong untuk jawaban ketik")
    void wordsPerMinute() {
        // answerUntilDone mengirim jawaban suara 60 detik.
        Integer voiced = api.awaitReport(finishedInterview("screening", Answers.STAR)).path("wpm");
        int words = Answers.STAR.split("\\s+").length;
        assertThat(voiced).isEqualTo(words);

        String typed = api.createId("screening", "friendly");
        api.start(typed);
        api.answer(typed, Answers.STAR);
        api.end(typed);
        assertThat(api.awaitReport(typed).<Integer>path("wpm")).isNull();
    }

    @Test
    @DisplayName("Kata pengisi (um, uh, like, you know) dihitung")
    void fillersCounted() {
        String id = api.createId("screening", "friendly");
        api.start(id);
        // um, uh, you know, um. Kata kerja "like" bukan kata pengisi.
        api.answerVoice(id, "Um, I think, uh, I like, you know, building things. Um.", 8_000);
        api.end(id);
        JsonPath r = api.awaitReport(id).jsonPath();
        assertThat(r.getInt("fillers")).isEqualTo(4);
        assertThat(r.getInt("answers")).isEqualTo(1);

        String typed = api.createId("screening", "friendly");
        api.start(typed);
        api.answer(typed, "Um, I think, uh, I like building things.");
        api.end(typed);
        assertThat(api.awaitReport(typed).<Integer>path("fillers")).as("tidak berlaku untuk ketikan").isNull();
    }
}
