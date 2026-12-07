from interviewbantu_voice.sentences import split_sentences
from interviewbantu_voice.timing import percentile


def test_emits_complete_sentence_and_keeps_remainder():
    out, rest = split_sentences("Halo, apa kabar hari ini? Saya ingin tahu lebih ba")
    assert out == ["Halo, apa kabar hari ini?"]
    assert rest == "Saya ingin tahu lebih ba"


def test_short_sentences_are_merged():
    out, rest = split_sentences("Oke. Baik sekali, mari kita mulai sesi ini. Lanjut")
    assert out == ["Oke. Baik sekali, mari kita mulai sesi ini."]
    assert rest == "Lanjut"


def test_no_sentence_yet():
    assert split_sentences("Halo apa kab") == ([], "Halo apa kab")


def test_percentile():
    assert percentile([100, 200, 300, 400], 50) == 250
    assert percentile([100], 95) == 100
