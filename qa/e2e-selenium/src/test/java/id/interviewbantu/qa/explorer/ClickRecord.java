package id.interviewbantu.qa.explorer;

/**
 * Satu klik yang dilakukan penjelajah dan apa yang terjadi sesudahnya.
 *
 * @param scenario  nama halaman/keadaan awal, misalnya "Landing (desktop)"
 * @param element   deskripsi elemen yang diklik seperti dilihat user
 * @param outcome   hasil yang teramati
 * @param detail    keterangan tambahan (URL tujuan, pesan error)
 * @param severity  OK, INFO, WARNING, atau BUG
 */
public record ClickRecord(String scenario, String element, Outcome outcome, String detail, Severity severity) {

    public enum Outcome {
        NAVIGATED("Pindah halaman"),
        UI_CHANGED("Tampilan berubah"),
        DIALOG_OPENED("Dialog terbuka"),
        NO_VISIBLE_CHANGE("Tidak ada perubahan yang terlihat"),
        CLICK_BLOCKED("Tombol tertutup elemen lain"),
        JS_ERROR("Error JavaScript"),
        BLANK_PAGE("Halaman kosong"),
        NOT_FOUND("Masuk ke halaman 404"),
        LEFT_APP("Keluar dari aplikasi"),
        MISSING_NAME("Tombol tanpa nama yang bisa dibaca");

        public final String label;

        Outcome(String label) {
            this.label = label;
        }
    }

    public enum Severity { OK, INFO, WARNING, BUG }
}
