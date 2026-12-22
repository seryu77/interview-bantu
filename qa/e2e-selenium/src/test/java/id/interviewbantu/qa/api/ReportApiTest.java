package id.interviewbantu.qa.api;

import static io.restassured.module.jsv.JsonSchemaValidator.matchesJsonSchemaInClasspath;
import static org.assertj.core.api.Assertions.assertThat;

import io.restassured.path.json.JsonPath;
import java.util.List;
import java.util.Map;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Order;
import org.junit.jupiter.api.Test;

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
        api.report(id).then()
                .statusCode(200)
                .body(matchesJsonSchemaInClasspath("schemas/report.schema.json"));
        JsonPath r = api.report(id).jsonPath();
        assertThat(r.getString("rubric_version")).isEqualTo("1.0-draft");
        assertThat(r.getList("dimensions.id", String.class))
                .as("dimensi behavioral dari rubrik v1")
                .containsExactly("A1", "A2", "A3", "A6", "A7", "A8", "A9", "D1", "D2", "D4");
    }

    @Test
    @DisplayName("Bobot dimensi teks sama dengan packages/rubric/rubric.v1.yaml (sumber kebenaran tunggal)")
    void weightsFollowRubric() {
        Map<String, Integer> behavioral = Map.of("A1", 8, "A2", 18, "A3", 18, "A6", 8, "A7", 3, "A8", 10, "A9", 12);
        JsonPath r = api.report(finishedInterview("behavioral", Answers.STAR)).jsonPath();
        behavioral.forEach((dim, w) -> assertThat(r.getFloat("dimensions.find { it.id == '" + dim + "' }.weight"))
                .as("bobot %s", dim).isEqualTo(w.floatValue()));
    }

    @Test
    @DisplayName("Setiap kutipan bukti benar-benar ada di jawaban user (tidak dikarang)")
    void evidenceIsQuotedFromTranscript() {
        String id = finishedInterview("behavioral", Answers.STAR);
        List<String> answers = api.transcript(id).jsonPath()
                .getList("turns.findAll { it.speaker == 'user' }.text", String.class);
        List<String> evidence = api.report(id).jsonPath()
                .getList("dimensions.findAll { it.evidence != null }.evidence", String.class);
        assertThat(evidence).isNotEmpty();
        assertThat(evidence).allSatisfy(e -> assertThat(answers).anyMatch(a -> a.contains(e)));
        assertThat(evidence).as("satu kalimat dipakai untuk satu dimensi saja").doesNotHaveDuplicates();
    }

    @Test
    @DisplayName("Jawaban STAR lengkap mendapat skor lebih tinggi dari jawaban asal-asalan")
    void betterAnswersScoreHigher() {
        int strong = api.report(finishedInterview("behavioral", Answers.STAR)).path("score");
        int weak = api.report(finishedInterview("behavioral", Answers.SHORT)).path("score");
        assertThat(strong).isGreaterThan(weak);
        assertThat(strong).isBetween(60, 100);
        assertThat(weak).isLessThan(40);
    }

    @Test
    @DisplayName("Kecepatan bicara (WPM) dihitung dari jawaban suara, kosong untuk jawaban ketik")
    void wordsPerMinute() {
        // answerUntilDone mengirim jawaban suara 60 detik.
        Integer voiced = api.report(finishedInterview("screening", Answers.STAR)).path("wpm");
        int words = Answers.STAR.split("\\s+").length;
        assertThat(voiced).isEqualTo(words);

        String typed = api.createId("screening", "friendly");
        api.start(typed);
        api.answer(typed, Answers.STAR);
        api.end(typed);
        assertThat(api.report(typed).<Integer>path("wpm")).isNull();
    }

    @Test
    @DisplayName("Kata pengisi (um, uh, like, you know) dihitung")
    void fillersCounted() {
        String id = api.createId("screening", "friendly");
        api.start(id);
        api.answer(id, "Um, I think, uh, I like, you know, building things. Um.");
        api.end(id);
        JsonPath r = api.report(id).jsonPath();
        assertThat(r.getInt("fillers")).isEqualTo(5);
        assertThat(r.getInt("answers")).isEqualTo(1);
    }
}
