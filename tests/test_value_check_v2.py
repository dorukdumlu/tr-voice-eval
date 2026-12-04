import pytest
from tn import SUITES, load
from value_check_v2 import agrees, values

# accepted readings the check does not read, as in version 1: per mille, and an English number word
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
        (
            "Çağrı merkezi 0850 222 0 333.",
            "Çağrı merkezi sıfır sekiz yüz elli, iki yüz yirmi iki, sıfır, üç yüz otuz üç.",
        ),
        ("Dışarısı -3 °C.", "Dışarısı eksi üç derece."),
        ("Faiz %3,5'ten %3,25'e indi.", "Faiz yüzde üç buçuktan yüzde üç virgül yirmi beşe indi."),
        ("2 bin 240 TL ceza.", "İki bin iki yüz kırk lira ceza."),
        ("Dahili 1234.", "Dahili on iki otuz dört."),
        ("Sonu 4521 ile biten kartınız.", "Sonu dört beş iki bir ile biten kartınız."),
        ("Görüşmeniz 10:15'te.", "Görüşmeniz on on beşte."),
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
        # what version 1 lets through: a scale word left out, the rest reading as the same digits
        ("Borcunuz 3.250 TL.", "Borcunuz üç iki yüz elli lira."),
        ("Borcunuz 3250 TL.", "Borcunuz üç iki yüz elli lira."),
        ("Limitiniz 45.000 TL.", "Limitiniz kırk beş sıfır sıfır sıfır lira."),
        ("Nüfus 1.250.000.", "Nüfus bir milyon iki yüz elli."),
    ],
)
def test_a_different_value_is_refused(written, spoken):
    assert not agrees(written, spoken)


def test_a_break_is_kept_between_numbers_said_one_after_the_other():
    assert values("üç iki yüz elli lira") == "3_250L"
    assert values("üç bin iki yüz elli lira") == "3250L"
    assert values("on on beşte") == "10_15"
    assert values("beş şubat iki bin yirmi yedi") == "5_2_2027"
