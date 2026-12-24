package id.interviewbantu.qa.api;

import static io.restassured.RestAssured.given;
import static org.assertj.core.api.Assertions.assertThat;
import static io.restassured.module.jsv.JsonSchemaValidator.matchesJsonSchemaInClasspath;
import static org.hamcrest.Matchers.containsString;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.hasSize;
import static org.hamcrest.Matchers.nullValue;

import io.restassured.response.Response;
import java.util.Map;
import java.util.stream.Stream;
import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Order;
import org.junit.jupiter.api.Test;
import org.junit.jupiter.params.ParameterizedTest;
import org.junit.jupiter.params.provider.Arguments;
import org.junit.jupiter.params.provider.CsvSource;
import org.junit.jupiter.params.provider.MethodSource;

@Order(11)
@DisplayName("API: membuat sesi")
class CreateSessionApiTest extends ApiTestBase {

    @Test
    @DisplayName("Sesi baru: 201, header Location, dan bentuk JSON sesuai kontrak")
    void createMatchesContract() {
        String id = api.create(SessionApi.body("screening", "Data Analyst", "friendly"))
                .then()
                .statusCode(201)
                .body(matchesJsonSchemaInClasspath("schemas/session.schema.json"))
                .body("status", equalTo("created"))
                .body("interviewer.name", equalTo("Gembul"))
                .body("started_at", nullValue())
                .body("turn_count", equalTo(0))
                .extract().path("id");
        api.get(id).then().statusCode(200).body("id", equalTo(id));
    }

    @ParameterizedTest(name = "{0}: {2} pertanyaan, {3} menit")
    @CsvSource({"screening, friendly, 5, 15", "behavioral, firm, 6, 25"})
    @DisplayName("Rencana interview sesuai tipe")
    void planPerType(String type, String persona, int questions, int minutes) {
        api.create(SessionApi.body(type, "Backend Engineer", persona)).then()
                .statusCode(201)
                .body("type", equalTo(type))
                .body("persona", equalTo(persona))
                .body("plan.questions", equalTo(questions))
                .body("plan.items", hasSize(questions))
                .body("plan.items[0].phase", equalTo("intro"))
                .body("plan.items[-1].phase", equalTo("candidate"))
                .body("plan.minutes", equalTo(minutes));
    }

    @ParameterizedTest(name = "lowongan \"{0}\": {1}")
    @CsvSource({"'', no_job_description", "Cari intern, job_description_too_short"})
    @DisplayName("Tanpa lowongan yang bisa dipakai: rencana standar, dan alasannya disebut")
    void standardPlanSaysWhy(String jd, String reason) {
        Map<String, Object> body = SessionApi.body("behavioral", "Analyst", "friendly");
        body.put("jd", jd);
        api.create(body).then()
                .statusCode(201)
                .body("plan.source", equalTo("standard"))
                .body("plan.reason", equalTo(reason))
                .body("plan.competencies", hasSize(0));
    }

    @Test
    @DisplayName("Nilai default: level junior, persona ramah, Bahasa Inggris, kamera mati")
    void defaults() {
        api.create(Map.of("type", "behavioral", "role", "Designer")).then()
                .statusCode(201)
                .body("level", equalTo("junior"))
                .body("persona", equalTo("friendly"))
                .body("language", equalTo("en"))
                .body("camera", equalTo(false))
                .body("jd", equalTo(""));
    }

    @Test
    @DisplayName("Spasi di awal dan akhir posisi dipotong")
    void roleIsTrimmed() {
        api.create(SessionApi.body("screening", "   QA Engineer   ", "firm")).then()
                .statusCode(201)
                .body("role", equalTo("QA Engineer"));
    }

    static Stream<Arguments> invalidBodies() {
        return Stream.of(
                Arguments.of("posisi tidak diisi", Map.of("type", "screening")),
                Arguments.of("posisi hanya spasi", Map.of("type", "screening", "role", "    ")),
                Arguments.of("posisi satu huruf", Map.of("type", "screening", "role", "A")),
                Arguments.of("posisi 101 karakter", Map.of("type", "screening", "role", "x".repeat(101))),
                Arguments.of("tipe tidak dikenal", Map.of("type", "dance", "role", "Analyst")),
                Arguments.of("tipe ditulis huruf besar", Map.of("type", "SCREENING", "role", "Analyst")),
                Arguments.of("persona lama 'tough'", Map.of("type", "screening", "role", "Analyst", "persona", "tough")),
                Arguments.of("level tidak dikenal", Map.of("type", "screening", "role", "Analyst", "level", "expert")),
                Arguments.of("Bahasa Indonesia (belum untuk hackathon)", Map.of("type", "screening", "role", "Analyst", "language", "id")),
                Arguments.of("kamera bukan boolean", Map.of("type", "screening", "role", "Analyst", "camera", "maybe")),
                Arguments.of("JD lebih dari 8000 karakter", Map.of("type", "screening", "role", "Analyst", "jd", "a".repeat(8001))),
                Arguments.of("field tak dikenal (salah ketik)", Map.of("type", "screening", "role", "Analyst", "personna", "firm")));
    }

    @ParameterizedTest(name = "{0}")
    @MethodSource("invalidBodies")
    @DisplayName("Isian tidak valid ditolak dengan 422")
    void rejectsInvalid(String why, Map<String, Object> body) {
        api.create(body).then().statusCode(422);
    }

    @ParameterizedTest(name = "{0}")
    @CsvSource({"technical", "final"})
    @DisplayName("Tipe yang belum tersedia ditolak dengan pesan jelas")
    void unavailableTypes(String type) {
        api.create(SessionApi.body(type, "Analyst", "friendly")).then()
                .statusCode(422)
                .body("detail", containsString("not available"));
    }

    @Test
    @DisplayName("Body bukan JSON yang sah ditolak dengan 422, bukan 500")
    void malformedJson() {
        given(spec).body("{\"type\": \"screening\", \"role\": ").post("/sessions").then().statusCode(422);
        given(spec).body("").post("/sessions").then().statusCode(422);
        given(spec).body("[]").post("/sessions").then().statusCode(422);
    }

    @Test
    @DisplayName("Header Location menunjuk ke sesi yang baru dibuat, dan alamat itu bisa dibuka")
    void locationPointsToSession() {
        Response r = api.create(SessionApi.body("behavioral", "Analyst", "friendly"));
        String id = r.path("id");
        assertThat(r.header("Location")).isEqualTo("/api/v1/sessions/" + id);
        given(spec).basePath("").get(r.header("Location")).then().statusCode(200).body("id", equalTo(id));
    }
}
