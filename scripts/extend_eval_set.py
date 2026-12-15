import argparse
import csv
from collections import Counter
from pathlib import Path

from reviews.db import get_connection
from reviews.eval_sampling import Candidate, category_needs, choose_candidates
from reviews.evaluation import read_gold
from reviews.labeling import BATCH_PROMPT_VERSION
from reviews.llm import DEFAULT_MODEL

COLUMNS = [
    "no",
    "review_id",
    "app_id",
    "score",
    "content",
    "kategori_1",
    "duygu_1",
    "kategori_2",
    "duygu_2",
    "kategori_3",
    "duygu_3",
    "not",
]

CANDIDATES_SQL = """
SELECT r.review_id, r.app_id, r.score, r.content,
       coalesce(array_agg(c.category) FILTER (WHERE c.category IS NOT NULL), '{}')
FROM reviews r
LEFT JOIN review_categories c
  ON c.review_id = r.review_id AND c.prompt_version = %s AND c.model = %s
WHERE length(r.content) >= %s
  AND NOT (r.review_id = ANY(%s::text[]))
GROUP BY r.review_id
ORDER BY random()
LIMIT %s
"""


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Değerlendirme setine az örnekli kategorileri kapatan, etiketsiz yorumlar ekle."
    )
    parser.add_argument("--eval-file", default="eval/eval_set.csv")
    parser.add_argument("--count", type=int, default=60, help="Eklenecek yorum sayısı")
    parser.add_argument("--target", type=int, default=10, help="Kategori başına hedef örnek")
    parser.add_argument("--min-length", type=int, default=60)
    parser.add_argument("--pool", type=int, default=3000, help="Rastgele çekilecek aday havuzu")
    parser.add_argument("--prompt-version", default=BATCH_PROMPT_VERSION)
    parser.add_argument("--model", default=DEFAULT_MODEL)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()

    path = Path(args.eval_file)
    with path.open(encoding="utf-8-sig") as f:
        existing = list(csv.DictReader(f))
    existing_ids = [row["review_id"] for row in existing]

    gold = read_gold(args.eval_file)
    gold_counts = Counter(name for pairs in gold.values() for name in pairs)
    needs = category_needs(gold_counts, args.target)
    print(f"Mevcut set: {len(existing)} yorum. Hedefin altındaki kategoriler:")
    for name, missing in sorted(needs.items(), key=lambda x: -x[1]):
        print(f"  {name:<20} {gold_counts.get(name, 0):>3} örnek, {missing} eksik")

    with get_connection() as conn:
        rows = conn.execute(
            CANDIDATES_SQL,
            (args.prompt_version, args.model, args.min_length, existing_ids, args.pool),
        ).fetchall()
    candidates = [Candidate(r[0], r[1], r[2], r[3], frozenset(r[4])) for r in rows]
    labeled = sum(1 for c in candidates if c.predicted)
    print(f"\nAday havuzu: {len(candidates)} yorum ({labeled} tanesinde model etiketi var)")
    if labeled == 0:
        print("Model etiketi yok; seçim uzunluk, düşük puan ve uygulama dengesine göre yapılacak.")

    chosen = choose_candidates(candidates, gold_counts, args.target, args.count)
    print(f"Seçilen: {len(chosen)} | uygulamalar: {dict(Counter(c.app_id for c in chosen))}")
    if args.dry_run:
        return

    next_no = max((int(row["no"]) for row in existing if row.get("no")), default=0) + 1
    with path.open("a", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=COLUMNS)
        for i, c in enumerate(chosen):
            writer.writerow(
                {
                    "no": next_no + i,
                    "review_id": c.review_id,
                    "app_id": c.app_id,
                    "score": c.score,
                    "content": c.content,
                }
            )
    print(f"{len(chosen)} etiketsiz satır {path} sonuna eklendi. Etiket sütunlarını elle doldur.")
    print("Etiketsiz satırlar ölçümde yok sayılır, yani yarım bıraksan da eval_labels.py çalışır.")


if __name__ == "__main__":
    main()
