package id.interviewbantu.qa.api;

import static io.restassured.module.jsv.JsonSchemaValidator.matchesJsonSchemaInClasspath;
import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.hasSize;
import static org.hamcrest.Matchers.notNullValue;
import static org.hamcrest.Matchers.startsWith;

import io.restassured.path.json.JsonPath;
import io.restassured.response.Response;
import java.util.List;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Order;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.ValueSource;

/**
 * Alur percakapan. Server tes memakai interviewer naskah (IB_INTERVIEWER=script), jadi teks AI
 * bisa diperiksa persis. Dengan Gemini, kalimatnya berubah tapi fase dan urutan tetap sama.
 */
@Order(12)
@DisplayName("API: alur interview")
class InterviewFlowApiTest extends ApiTestBase {

    @Test
    @DisplayName("Interview screening utuh: pembuka, 3 pertanyaan, pertanyaan kandidat, penutup, laporan")
    void fullScreeningInterview() {
        String id = api.createId("screening", "friendly");

        api.start(id).then()
                .statusCode(200)
                .body(matchesJsonSchemaInClasspath("schemas/exchange.schema.json"))
                .body("done", equalTo(false))
                .body("session.status", equalTo("live"))
                .body("session.started_at", notNullValue())
                .body("ai", hasSize(1))
                .body("ai[0].phase", equalTo("intro"))
                .body("ai[0].text", startsWith("Hi, I'm Gembul"))
                .body("ai[0].text", containsString("Product Manager Intern"));

        Response last = api.answerUntilDone(id, Answers.STAR, 12);
        last.then()
                .body(matchesJsonSchemaInClasspath("schemas/exchange.schema.json"))
                .body("session.status", equalTo("evaluating"))
                .body("session.ended_early", equalTo(false));

        List<String> aiPhases = api.transcript(id).jsonPath().getList("turns.findAll { it.speaker == 'ai' }.phase");
        assertThat(aiPhases)
                .startsWith("intro", "warmup", "core", "core", "candidate")
                .endsWith("closing");

        api.awaitReport(id).then().statusCode(200).body("session_id", equalTo(id));
        api.get(id).then().body("status", equalTo("completed"));
    }

    @Test
    @DisplayName("Persona Tegas membuka dengan nada formal, berbeda dari Ramah")
    void firmPersonaOpener() {
        String firm = api.start(api.createId("behavioral", "firm")).path("ai[0].text");
        String friendly = api.start(api.createId("behavioral", "friendly")).path("ai[0].text");
        assertThat(firm).startsWith("Good morning. I'm Gembul");
        assertThat(friendly).isNotEqualTo(firm);
    }

    /** Mulai sesi behavioral, lalu jawab pembuka dan warmup supaya sampai di pertanyaan inti pertama. */
    private String atFirstCoreQuestion(String persona) {
        String id = api.createId("behavioral", persona);
        api.start(id);
        api.answer(id, "I'm a final-year student.").then().body("ai[0].phase", equalTo("warmup"));
        api.answer(id, "Building apps.").then()
                .body("ai[0].phase", equalTo("core"))
                .body("ai[0].probe", equalTo(false));
        return id;
    }

    @Test
    @DisplayName("Pembuka dan warmup tidak pernah digali walau jawabannya sangat pendek")
    void introAndWarmupNeverProbed() {
        String id = api.createId("screening", "friendly");
        api.start(id);
        api.answer(id, "Hi.").then().body("ai[0].probe", equalTo(false)).body("ai[0].phase", equalTo("warmup"));
        api.answer(id, "Money.").then().body("ai[0].probe", equalTo(false)).body("ai[0].phase", equalTo("core"));
    }

    @Test
    @DisplayName("Jawaban inti yang kurang digali paling banyak dua kali, tentang bagian yang berbeda")
    void thinAnswerProbedTwiceAtMost() {
        String id = atFirstCoreQuestion("friendly");
        JsonPath first = api.answer(id, Answers.SHORT).jsonPath();
        assertThat(first.getBoolean("ai[0].probe")).isTrue();
        assertThat(first.getString("ai[0].text")).contains("specific example");
        int q = first.getInt("ai[0].question_index");

        JsonPath second = api.answer(id, Answers.SHORT).jsonPath();
        assertThat(second.getBoolean("ai[0].probe")).isTrue();
        assertThat(second.getInt("ai[0].question_index")).isEqualTo(q);
        assertThat(second.getString("ai[0].text")).isNotEqualTo(first.getString("ai[0].text"));

        JsonPath next = api.answer(id, Answers.SHORT).jsonPath();
        assertThat(next.getBoolean("ai[0].probe")).as("tidak boleh digali tiga kali").isFalse();
        assertThat(next.getInt("ai[0].question_index")).isEqualTo(q + 1);
    }

    @Test
    @DisplayName("Behavioral: cerita yang hanya menyebut 'tim' ditanya peran pribadinya")
    void teamOnlyAnswerAsksPersonalRole() {
        String id = atFirstCoreQuestion("friendly");
        api.answer(id, Answers.TEAM_ONLY).then()
                .body("ai[0].probe", equalTo(true))
                .body("ai[0].text", containsString("Which part did you do yourself?"));
    }

    @Test
    @DisplayName("Behavioral: hanya 'diskusi sama tim' tanpa hasil, campuran Indonesia dan Inggris, ditanya hasilnya")
    void discussionWithoutResultAsksForResult() {
        String id = atFirstCoreQuestion("friendly");
        api.answer(id, Answers.MIXED_NO_RESULT).then()
                .body("ai[0].probe", equalTo(true))
                .body("ai[0].text", containsString("How did it turn out?"));
        api.answer(id, "Akhirnya server jalan lagi and we finished the demo.").then()
                .body("ai[0].probe", equalTo(false));
    }

    @Test
    @DisplayName("Kandidat yang tidak punya contohnya tidak didesak")
    void candidateWithoutExampleIsNotPushed() {
        String id = atFirstCoreQuestion("friendly");
        api.answer(id, "I don't remember a situation like that.").then().body("ai[0].probe", equalTo(false));
    }

    @Test
    @DisplayName("Jawaban STAR lengkap langsung lanjut ke pertanyaan berikutnya tanpa digali")
    void completeStarNotProbed() {
        String id = atFirstCoreQuestion("friendly");
        api.answer(id, Answers.STAR).then()
                .body("ai[0].probe", equalTo(false))
                .body("ai[0].phase", equalTo("core"));
    }

    /** Jawab semua pertanyaan dengan jawaban STAR sampai interviewer menanyakan "ada pertanyaan?". */
    private String atCandidateQuestions() {
        String id = api.createId("screening", "friendly");
        api.start(id);
        for (int i = 0; i < 10; i++) {
            if ("candidate".equals(api.answer(id, Answers.STAR).path("ai[0].phase"))) return id;
        }
        throw new AssertionError("Fase pertanyaan kandidat tidak tercapai");
    }

    @Test
    @DisplayName("Kandidat menjawab 'No' saat ditanya: interviewer langsung menutup")
    void candidateHasNoQuestion() {
        String id = atCandidateQuestions();
        api.answer(id, "No, thank you.").then()
                .body("done", equalTo(true))
                .body("ai", hasSize(1))
                .body("ai[0].phase", equalTo("closing"));
    }

    @Test
    @DisplayName("Kandidat bertanya balik: interviewer menjawab dulu, baru menutup")
    void candidateAsksQuestion() {
        String id = atCandidateQuestions();
        api.answer(id, "What does success look like in the first three months?").then()
                .body("done", equalTo(true))
                .body("ai", hasSize(2))
                .body("ai[0].phase", equalTo("candidate"))
                .body("ai[1].phase", equalTo("closing"));
    }

    @ParameterizedTest(name = "{0}")
    @ValueSource(strings = {"No, but what is the salary range?", "Now, what are the hours?"})
    @DisplayName("Pertanyaan yang diawali 'No' atau 'Now' tetap dijawab, bukan dianggap menolak")
    void questionStartingWithNo(String text) {
        api.answer(atCandidateQuestions(), text).then()
                .body("ai", hasSize(2))
                .body("ai[0].kind", equalTo("answer_candidate"));
    }

    @Test
    @DisplayName("Minta diulang: pertanyaan yang sama diucapkan lagi, dan jawaban berikutnya tetap untuk soal itu")
    void repeatRequest() {
        String id = atFirstCoreQuestion("friendly");
        String question = "Tell me about a time you disagreed with a teammate or a manager. What happened?";
        api.answer(id, "Sorry, could you repeat the question?").then()
                .body("ai[0].kind", equalTo("repeat"))
                .body("ai[0].text", containsString(question))
                .body("ai[0].question_index", equalTo(2));
        api.answer(id, Answers.STAR).then()
                .body("ai[0].kind", equalTo("ask"))
                .body("ai[0].question_index", equalTo(3));
    }

    @Test
    @DisplayName("Setiap kalimat interviewer mencatat penulisnya")
    void writerIsRecorded() {
        String id = atFirstCoreQuestion("friendly");
        JsonPath t = api.transcript(id).jsonPath();
        assertThat(t.getList("turns.findAll { it.speaker == 'ai' }.writer", String.class))
                .containsOnly("script-v1");
        assertThat(t.getString("turns[1].writer")).isNull();
    }

    @Test
    @DisplayName("Transkrip berurutan, nomor giliran tidak loncat, jawaban user tercatat apa adanya")
    void transcriptIsOrderedAndVerbatim() {
        String id = api.createId("behavioral", "friendly");
        api.start(id);
        String answer = "  I'm a student who likes data.  ";
        api.answer(id, answer);
        api.answer(id, Answers.STAR);

        JsonPath t = api.transcript(id).then().statusCode(200).extract().jsonPath();
        List<Integer> seq = t.getList("turns.seq", Integer.class);
        assertThat(seq).containsExactly(0, 1, 2, 3, 4);
        assertThat(t.getList("turns.speaker", String.class)).containsExactly("ai", "user", "ai", "user", "ai");
        assertThat(t.getString("turns[1].text")).isEqualTo(answer.strip());
        assertThat(t.getString("turns[1].input_mode")).isEqualTo("text");
        api.get(id).then().body("turn_count", equalTo(5));
    }
}
