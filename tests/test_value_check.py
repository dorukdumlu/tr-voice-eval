import pytest
from tn import SUITES, load
from value_check import agrees, values

# accepted readings the check does not read: per mille, and an English number word
OUT_OF_SCOPE = {("banking", "b031"), ("numbers", "190")}


@pytest.mark.parametrize("name", list(SUITES))
def test_every_reference_agrees_with_its_written_text(name):
    refused = [
        (r["id"], s)
        for r in load(name)
        for s in r["spoken"].split("|")
        if not agrees(r["written"], s) and (name, r["id"]) not in OUT_OF_SCOPE
    ]
    assert refused == []


@pytest.mark.parametrize(
    "written,spoken",
    [
        ("Bakiyeniz 1.250,50 TL.", "Bakiyeniz bin iki yüz elli lira elli kuruş."),
        ("Bakiyeniz 1.250,50 TL.", "Bakiyeniz bin iki yüz elli virgül elli lira."),
        ("Kartınızdan 0,75 TL kesildi.", "Kartınızdan yetmiş beş kuruş kesildi."),
        ("Limitiniz 2,5 milyon TL.", "Limitiniz iki milyon beş yüz bin lira."),
        ("Ekstreniz 05.02.2027'de kesilecek.", "Ekstreniz beş şubat iki bin yirmi yedide kesilecek."),
        ("Saat 17:00'ye kadar.", "Saat on yediye kadar."),
        ("Sizi 14.30'da arayacağız.", "Sizi on dört buçukta arayacağız."),
        ("Çağrı merkezi 0850 222 0 333.", "Çağrı merkezi sıfır sekiz beş sıfır iki iki iki sıfır üç üç üç."),
        ("Dışarısı -3 °C.", "Dışarısı eksi üç derece."),
        ("Faiz %3,5'ten %3,25'e indi.", "Faiz yüzde üç buçuktan yüzde üç virgül yirmi beşe indi."),
        ("2 bin 240 TL ceza.", "İki bin iki yüz kırk lira ceza."),
    ],
)
def test_readings_of_the_same_values_agree(written, spoken):
    assert agrees(written, spoken)


@pytest.mark.parametrize(
    "written,spoken",
    [
        ("Bakiyeniz 1.250,50 TL.", "Bakiyeniz bin iki yüz elli lira."),
        ("Bakiyeniz 1.250,50 TL.", "Bakiyeniz bin iki yüz elli kuruş elli lira."),
        ("Kartınızdan 0,75 TL kesildi.", "Kartınızdan yetmiş beş lira kesildi."),
        ("Ekstreniz 05.02.2027'de kesilecek.", "Ekstreniz beş mart iki bin yirmi yedide kesilecek."),
        ("Saat 17:00'ye kadar.", "Saat on yedi buçuğa kadar."),
        ("Görüşmeniz 10:15'te.", "Görüşmeniz on bir beşte."),
        ("Dışarısı -3 °C.", "Dışarısı üç derece."),
        ("Aylık faiz %4,25.", "Aylık faiz dört virgül yirmi beş."),
    ],
)
def test_a_different_value_is_refused(written, spoken):
    assert not agrees(written, spoken)


def test_numbers_are_read_in_words():
    assert values("bin dokuz yüz yetmiş beşte") == "1975"
    assert values("on on beşte") == "1015"
    assert values("artı doksan iki yüz on iki") == "90212"
    assert values("iki virgül beş milyon lira") == "2,51000000L"
    assert values("dördüncü onuncusu") == "410"
