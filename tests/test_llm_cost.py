import pytest

from reviews.llm import estimate_cost


@pytest.fixture
def fiyatlar(monkeypatch):
    monkeypatch.setenv("GEMINI_INPUT_USD_PER_M", "0.30")
    monkeypatch.setenv("GEMINI_OUTPUT_USD_PER_M", "2.50")


def test_maliyet_token_ve_fiyattan_hesaplanir(fiyatlar):
    assert estimate_cost(1_000_000, 100_000) == pytest.approx(0.30 + 0.25)


def test_fiyat_tanimli_degilse_maliyet_bos(monkeypatch):
    monkeypatch.delenv("GEMINI_INPUT_USD_PER_M", raising=False)
    monkeypatch.delenv("GEMINI_OUTPUT_USD_PER_M", raising=False)
    assert estimate_cost(1000, 100) is None


def test_token_sayisi_yoksa_maliyet_bos(fiyatlar):
    assert estimate_cost(None, 100) is None
