package id.interviewbantu.qa.api;

import static org.assertj.core.api.Assertions.fail;

import id.interviewbantu.qa.support.TestConfig;
import io.restassured.RestAssured;
import io.restassured.builder.RequestSpecBuilder;
import io.restassured.filter.log.LogDetail;
import io.restassured.http.ContentType;
import io.restassured.specification.RequestSpecification;
import org.junit.jupiter.api.BeforeAll;
import org.junit.jupiter.api.Tag;

/**
 * Dasar semua tes API. Server API harus sudah jalan (pnpm dev:api atau pnpm qa:api-server).
 * Ditandai {@code @Tag("api")} supaya bisa dijalankan terpisah dari tes browser: mvn test -Dgroups=api
 */
@Tag("api")
public abstract class ApiTestBase {

    protected static RequestSpecification spec;
    protected static SessionApi api;

    @BeforeAll
    static void connect() {
        RestAssured.enableLoggingOfRequestAndResponseIfValidationFails(LogDetail.ALL);
        spec = new RequestSpecBuilder()
                .setBaseUri(TestConfig.apiUrl())
                .setBasePath("/api/v1")
                .setContentType(ContentType.JSON)
                .setAccept(ContentType.JSON)
                .build();
        api = new SessionApi(spec);
        try {
            RestAssured.given(spec).get("/health").then().statusCode(200);
        } catch (Exception | AssertionError e) {
            fail("API tidak bisa dihubungi di " + TestConfig.apiUrl()
                    + ". Jalankan dulu: pnpm qa:api-server (" + e.getMessage() + ")");
        }
    }
}
