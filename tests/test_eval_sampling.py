from collections import Counter

from reviews.eval_sampling import Candidate, category_needs, choose_candidates


def aday(rid: str, app: str = "a", score: int = 3, *kategoriler: str) -> Candidate:
    return Candidate(rid, app, score, "metin", frozenset(kategoriler))


def test_hedefe_ulasmis_ve_siniflandirilamaz_kategoriler_eksik_sayilmaz():
    needs = category_needs(Counter({"hiz": 10, "siniflandirilamaz": 0, "arayuz": 7}), target=10)
    assert "hiz" not in needs
    assert "siniflandirilamaz" not in needs
    assert needs["arayuz"] == 3


def test_eksik_kategoriyi_kapatan_aday_once_secilir():
    adaylar = [aday("1", "a", 1), aday("2", "a", 5, "arayuz")]
    secilen = choose_candidates(adaylar, Counter({"arayuz": 0}), target=5, total=1)
    assert [c.review_id for c in secilen] == ["2"]


def test_kategori_dolunca_artik_oncelik_vermez():
    adaylar = [aday("1", "a", 5, "arayuz"), aday("2", "b", 5, "arayuz"), aday("3", "c", 5, "hiz")]
    gold = Counter({"arayuz": 9, "hiz": 9})
    secilen = choose_candidates(adaylar, gold, target=10, total=2)
    ids = {c.review_id for c in secilen}
    assert "3" in ids
    assert len(ids & {"1", "2"}) == 1


def test_etiketsiz_adaylarda_uygulama_dengesi_ve_dusuk_puan_oncelikli():
    adaylar = [aday("1", "a", 1), aday("2", "a", 1), aday("3", "b", 4), aday("4", "b", 2)]
    secilen = choose_candidates(adaylar, Counter(), target=10, total=2)
    assert {c.app_id for c in secilen} == {"a", "b"}
    assert "4" in {c.review_id for c in secilen}


def test_toplam_sayiyi_asmaz():
    adaylar = [aday(str(i)) for i in range(10)]
    assert len(choose_candidates(adaylar, Counter(), target=10, total=3)) == 3
