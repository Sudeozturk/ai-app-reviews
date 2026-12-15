"""Değerlendirme setini az örnekli kategorilere doğru genişletmek için aday seçimi."""

from collections import Counter
from dataclasses import dataclass

from reviews.labeling import CATEGORIES


@dataclass(frozen=True)
class Candidate:
    review_id: str
    app_id: str
    score: int
    content: str
    predicted: frozenset[str] = frozenset()


def category_needs(gold_counts: Counter[str], target: int) -> dict[str, int]:
    """Her kategori için hedefe ulaşmak için kaç örnek daha gerektiği."""
    ignored = {"siniflandirilamaz"}
    return {
        name: target - gold_counts.get(name, 0)
        for name in CATEGORIES
        if name not in ignored and gold_counts.get(name, 0) < target
    }


def choose_candidates(
    candidates: list[Candidate],
    gold_counts: Counter[str],
    target: int,
    total: int,
) -> list[Candidate]:
    """Eksik kategorileri kapatan adayları öncelikle, uygulamalar arasında dengeli seçer.

    Model etiketi olan adaylar, hâlâ eksik bir kategoriye düştükleri ölçüde puan alır.
    Model etiketi olmayanlar (ya da hiçbir eksiği kapatmayanlar) kalan yeri doldurur;
    bunlar arasında düşük yıldızlı yorumlar öne alınır, çünkü şikayet içerme olasılıkları
    daha yüksektir.
    """
    needs = category_needs(gold_counts, target)
    per_app: Counter[str] = Counter()
    chosen: list[Candidate] = []
    pool = list(candidates)

    while pool and len(chosen) < total:

        def key(c: Candidate) -> tuple[int, int, int]:
            covered = sum(1 for name in c.predicted if needs.get(name, 0) > 0)
            return (-covered, per_app[c.app_id], c.score)

        pool.sort(key=key)
        best = pool.pop(0)
        chosen.append(best)
        per_app[best.app_id] += 1
        for name in best.predicted:
            if needs.get(name, 0) > 0:
                needs[name] -= 1
    return chosen
