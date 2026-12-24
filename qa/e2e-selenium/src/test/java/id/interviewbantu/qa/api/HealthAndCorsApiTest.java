package id.interviewbantu.qa.api;

import static io.restassured.RestAssured.given;
import static org.hamcrest.Matchers.equalTo;
import static org.hamcrest.Matchers.lessThan;
import static org.hamcrest.Matchers.nullValue;

import org.junit.jupiter.api.DisplayName;
import org.junit.jupiter.api.Order;
import org.junit.jupiter.api.Test;

@Order(10)
@DisplayName("API: kesehatan server dan CORS")
class HealthAndCorsApiTest extends ApiTestBase {

    @Test
    @DisplayName("Health check menjawab ok dalam waktu kurang dari 1 detik")
    void healthIsFast() {
        given(spec).get("/health").then()
                .statusCode(200)
                .body("status", equalTo("ok"))
                .time(lessThan(1000L));
    }

    @Test
    @DisplayName("Web app di localhost:5173 boleh memanggil API (preflight CORS lolos)")
    void corsAllowsWebApp() {
        given(spec)
                .header("Origin", "http://localhost:5173")
                .header("Access-Control-Request-Method", "POST")
                .header("Access-Control-Request-Headers", "content-type")
                .options("/sessions")
                .then()
                .statusCode(200)
                .header("Access-Control-Allow-Origin", "http://localhost:5173");
    }

    @Test
    @DisplayName("Situs lain tidak mendapat izin CORS")
    void corsBlocksOtherOrigins() {
        given(spec)
                .header("Origin", "https://evil.example")
                .get("/health")
                .then()
                .statusCode(200)
                .header("Access-Control-Allow-Origin", nullValue());
    }

    @Test
    @DisplayName("Alamat yang tidak ada menjawab 404, method yang salah menjawab 405")
    void unknownRouteAndWrongMethod() {
        given(spec).get("/does-not-exist").then().statusCode(404);
        given(spec).put("/sessions").then().statusCode(405);
    }

    @Test
    @DisplayName("Privasi: daftar sesi semua orang tidak bisa diminta")
    void sessionsCannotBeListed() {
        api.createId("screening", "friendly");
        given(spec).get("/sessions").then().statusCode(405).body("detail", equalTo("Method Not Allowed"));
    }
}
