package id.interviewbantu.qa.api;

import static io.restassured.RestAssured.given;

import io.restassured.response.Response;
import io.restassured.specification.RequestSpecification;
import java.util.HashMap;
import java.util.Map;

/**
 * Pembungkus endpoint sesi, setara Page Object di tes browser: tes membaca seperti alur user,
 * bukan daftar URL. Method mengembalikan {@link Response} mentah supaya tes tetap bisa memeriksa
 * status code dan header sendiri.
 */
public final class SessionApi {
    private final RequestSpecification spec;

    SessionApi(RequestSpecification spec) {
        this.spec = spec;
    }

    public static Map<String, Object> body(String type, String role, String persona) {
        Map<String, Object> b = new HashMap<>();
        b.put("type", type);
        b.put("role", role);
        b.put("persona", persona);
        return b;
    }

    public Response create(Object body) {
        return given(spec).body(body).post("/sessions");
    }

    /** Buat sesi valid dan kembalikan id-nya. */
    public String createId(String type, String persona) {
        return create(body(type, "Product Manager Intern", persona))
                .then().statusCode(201).extract().path("id");
    }

    public Response get(String id) {
        return given(spec).get("/sessions/{id}", id);
    }

    public Response start(String id) {
        return given(spec).post("/sessions/{id}/start", id);
    }

    public Response answer(String id, String text) {
        return given(spec).body(Map.of("text", text)).post("/sessions/{id}/answer", id);
    }

    /** Jawaban dengan kunci idempotensi: kiriman ulang memakai turn_id yang sama. */
    public Response answerWithId(String id, String text, String turnId) {
        return given(spec).body(Map.of("text", text, "turn_id", turnId))
                .post("/sessions/{id}/answer", id);
    }

    public Response answerVoice(String id, String text, int durationMs) {
        return given(spec)
                .body(Map.of("text", text, "input_mode", "voice", "duration_ms", durationMs))
                .post("/sessions/{id}/answer", id);
    }

    public Response end(String id) {
        return given(spec).post("/sessions/{id}/end", id);
    }

    public Response transcript(String id) {
        return given(spec).get("/sessions/{id}/transcript", id);
    }

    /** Satu kali baca, apa adanya: 202 berarti masih dinilai. */
    public Response report(String id) {
        return given(spec).get("/sessions/{id}/report", id);
    }

    /** Tunggu penilaian selesai seperti web: baca ulang selama jawabannya 202. */
    public Response awaitReport(String id) {
        long deadline = System.nanoTime() + java.time.Duration.ofSeconds(10).toNanos();
        while (true) {
            Response r = report(id);
            if (r.statusCode() != 202) return r;
            r.then().body("status", org.hamcrest.Matchers.equalTo("evaluating"));
            if (System.nanoTime() > deadline) {
                throw new AssertionError("Laporan masih evaluating setelah 10 detik");
            }
            try {
                Thread.sleep(50);
            } catch (InterruptedException e) {
                Thread.currentThread().interrupt();
                throw new IllegalStateException(e);
            }
        }
    }

    public Response evaluate(String id) {
        return given(spec).post("/sessions/{id}/evaluate", id);
    }

    public Response delete(String id) {
        return given(spec).delete("/sessions/{id}", id);
    }

    /** Jawab terus dengan teks yang sama sampai interview selesai. Batas giliran mencegah loop tanpa akhir. */
    public Response answerUntilDone(String id, String text, int maxTurns) {
        for (int i = 0; i < maxTurns; i++) {
            Response r = answerVoice(id, text, 60_000);
            r.then().statusCode(200);
            if (r.<Boolean>path("done")) return r;
        }
        throw new AssertionError("Interview tidak selesai setelah " + maxTurns + " jawaban");
    }
}
