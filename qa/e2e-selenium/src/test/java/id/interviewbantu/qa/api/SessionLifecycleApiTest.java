package id.interviewbantu.qa.api;

import static org.assertj.core.api.Assertions.assertThat;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.notNullValue;
import static org.hamcrest.Matchers.nullValue;

import io.restassured.response.Response;
import java.util.List;
import java.util.concurrent.Callable;
import java.util.concurrent.ExecutorService;
import java.util.concurrent.Executors;
import java.util.concurrent.Future;
import java.util.function.Function;
import java.util.stream.Stream;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Order;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.MethodSource;

@Order(13)
@DisplayName("API: status sesi, hapus, dan urutan langkah yang salah")
class SessionLifecycleApiTest extends ApiTestBase {

    @Test
    @DisplayName("Menjawab sebelum sesi dimulai ditolak dengan 409")
    void answerBeforeStart() {
        String id = api.createId("screening", "friendly");
        api.answer(id, "Hello?").then().statusCode(409).body("detail", containsString("created"));
    }

    @Test
    @DisplayName("Menekan mulai dua kali: yang kedua ditolak, pembuka tidak terulang")
    void doubleStart() {
        String id = api.createId("screening", "friendly");
        api.start(id).then().statusCode(200);
        api.start(id).then().statusCode(409);
        api.get(id).then().body("turn_count", equalTo(1));
    }

    @Test
    @DisplayName("Laporan belum bisa dibuka sebelum sesi selesai")
    void reportBeforeEnd() {
        String id = api.createId("behavioral", "friendly");
        api.report(id).then().statusCode(409);
        api.start(id);
        api.report(id).then().statusCode(409);
    }

    @Test
    @DisplayName("Akhiri lebih awal: sesi selesai, laporan tersedia, ditandai berhenti di tengah")
    void endEarly() {
        String id = api.createId("behavioral", "friendly");
        api.start(id);
        api.answer(id, Answers.STAR);
        api.end(id).then()
                .statusCode(200)
                .body("status", equalTo("evaluating"))
                .body("ended_early", equalTo(true))
                .body("ended_at", notNullValue());
        api.awaitReport(id).then().statusCode(200)
                .body("status", equalTo("completed"))
                .body("answers", equalTo(1));
    }

    @Test
    @DisplayName("Setelah selesai: tidak bisa menjawab atau mengakhiri lagi")
    void nothingAfterEnd() {
        String id = api.createId("screening", "firm");
        api.start(id);
        api.end(id).then().statusCode(200);
        api.answer(id, "One more thing!").then().statusCode(409);
        api.end(id).then().statusCode(409);
        api.start(id).then().statusCode(409);
    }

    @Test
    @DisplayName("Akhiri sesi yang belum dimulai: laporan sah tanpa skor, bukan skor 0 yang menyesatkan")
    void endWithoutStarting() {
        String id = api.createId("screening", "friendly");
        api.end(id).then().statusCode(200);
        api.awaitReport(id).then().statusCode(200)
                .body("answers", equalTo(0))
                .body("score", nullValue())
                .body("signal", nullValue());
    }

    static Stream<Arguments> endpointsForUnknownId() {
        Function<String, Response> get = id -> api.get(id);
        Function<String, Response> start = id -> api.start(id);
        Function<String, Response> answer = id -> api.answer(id, "hi");
        Function<String, Response> end = id -> api.end(id);
        Function<String, Response> transcript = id -> api.transcript(id);
        Function<String, Response> report = id -> api.report(id);
        Function<String, Response> evaluate = id -> api.evaluate(id);
        Function<String, Response> delete = id -> api.delete(id);
        return Stream.of(
                Arguments.of("GET sesi", get),
                Arguments.of("POST start", start),
                Arguments.of("POST answer", answer),
                Arguments.of("POST end", end),
                Arguments.of("GET transcript", transcript),
                Arguments.of("GET report", report),
                Arguments.of("POST evaluate", evaluate),
                Arguments.of("DELETE", delete));
    }

    @ParameterizedTest(name = "{0}")
    @MethodSource("endpointsForUnknownId")
    @DisplayName("Id sesi yang tidak ada menjawab 404 di semua endpoint")
    void unknownIdIs404(String name, Function<String, Response> call) {
        call.apply("00000000-0000-4000-8000-000000000000").then()
                .statusCode(404)
                .body("detail", equalTo("Session not found"));
    }

    @Test
    @DisplayName("Hapus sesi: transkrip dan laporan ikut hilang, hapus kedua kali menjawab 404")
    void deleteRemovesEverything() {
        String id = api.createId("behavioral", "friendly");
        api.start(id);
        api.answer(id, Answers.STAR);
        api.end(id);

        api.delete(id).then().statusCode(204);
        api.get(id).then().statusCode(404);
        api.transcript(id).then().statusCode(404);
        api.report(id).then().statusCode(404);
        api.delete(id).then().statusCode(404);
    }

    @Test
    @DisplayName("Kirim ulang dengan turn_id yang sama: hasil pertama dikembalikan, jawaban tidak dobel")
    void retryWithSameTurnId() {
        String id = api.createId("behavioral", "friendly");
        api.start(id);
        Response first = api.answerWithId(id, Answers.STAR, "turn-0001");
        Response again = api.answerWithId(id, Answers.STAR, "turn-0001");
        first.then().statusCode(200);
        again.then().statusCode(200);
        assertThat(again.<List<Object>>path("ai")).isEqualTo(first.<List<Object>>path("ai"));
        api.get(id).then().body("turn_count", equalTo(3));
        api.answerWithId(id, "A different answer", "turn-0001").then().statusCode(409);
        api.answerWithId(id, "Hello", "short").then().statusCode(422);
    }

    @Test
    @DisplayName("Nilai ulang hanya untuk penilaian yang gagal atau memakai cadangan")
    void evaluateAgainOnlyWhenNeeded() {
        String id = api.createId("behavioral", "friendly");
        api.evaluate(id).then().statusCode(409);
        api.end(id);
        api.awaitReport(id).then().statusCode(200);
        api.evaluate(id).then().statusCode(409).body("detail", containsString("nothing to evaluate"));
    }

    @Test
    @DisplayName("Dua jawaban dikirim bersamaan (klik ganda): alur tetap maju satu per satu")
    void concurrentAnswers() throws Exception {
        String id = api.createId("behavioral", "friendly");
        api.start(id);
        Callable<Integer> send = () -> api.answer(id, Answers.STAR).then().statusCode(200)
                .extract().path("ai[0].question_index");
        List<Integer> questions;
        try (ExecutorService pool = Executors.newFixedThreadPool(2)) {
            List<Future<Integer>> fs = pool.invokeAll(List.of(send, send));
            questions = fs.stream().map(f -> {
                try {
                    return f.get();
                } catch (Exception e) {
                    throw new IllegalStateException(e);
                }
            }).sorted().toList();
        }
        assertThat(questions).as("setiap kiriman maju tepat satu pertanyaan").containsExactly(1, 2);
        List<Integer> seq = api.transcript(id).jsonPath().getList("turns.seq", Integer.class);
        assertThat(seq).isEqualTo(java.util.stream.IntStream.range(0, seq.size()).boxed().toList());
    }
}
