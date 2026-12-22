package id.interviewbantu.qa.api;

/** Contoh jawaban kandidat. Data tiruan, bukan jawaban user nyata. */
final class Answers {
    private Answers() {}

    /** Jawaban STAR lengkap: ada peran pribadi ("I"), tindakan, dan hasil berangka. */
    static final String STAR =
            "During my final year project I led a team of four students. Our designer wanted a social feed, "
                    + "but I decided to show him feedback from 30 students who mostly asked for faster booking. "
                    + "In the end we launched two weeks earlier and bookings increased by 40 percent. "
                    + "I learned to agree on priorities at the start.";

    /** Cukup panjang, tapi hanya bercerita tentang tim dan tanpa angka. */
    static final String TEAM_ONLY =
            "The team had a hard time with the deadline, so the team met every day and the team "
                    + "talked to the client a lot and the team changed the plan together and the team "
                    + "worked on the weekend as well until the project was accepted by the client.";

    static final String SHORT = "It went fine.";
}
