from pathlib import Path

import pandas as pd

project_dir = Path(__file__).resolve().parents[1]
reference_dir = project_dir / ".verification" / "published"

# Check Python and SQL exports separately.
expected_counts = {"results": 4, "sql_exports": 7}
checked = 0

for folder, expected_count in expected_counts.items():
    published_files = sorted((reference_dir / folder).glob("*.csv"))
    current_files = sorted((project_dir / folder).glob("*.csv"))

    # Require the expected files on both sides.
    assert len(published_files) == expected_count, (
        f"{folder}: expected {expected_count} preserved CSVs."
    )
    assert {p.name for p in current_files} == {
        p.name for p in published_files
    }, f"{folder}: published and regenerated filenames differ."

    for published_file in published_files:
        current_file = project_dir / folder / published_file.name

        # Preserve identifiers, missing fields, and exact numeric text.
        published = pd.read_csv(
            published_file, dtype="string", keep_default_na=False
        )
        current = pd.read_csv(
            current_file, dtype="string", keep_default_na=False
        )

        # Compare every field, row, and column in saved order.
        pd.testing.assert_frame_equal(
            current,
            published,
            check_exact=True,
            obj=f"{folder}/{published_file.name}",
        )

        print(
            f"PASS: {folder}/{published_file.name} "
            f"— {len(current):,} rows match."
        )
        checked += 1

assert checked == 11
print("\nFresh-download comparison passed: all 11 CSVs match.")
print("Separate missing-ID and cancellation results are unchanged.")