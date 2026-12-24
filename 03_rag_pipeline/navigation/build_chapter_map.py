"""Build a local chapter map from the supplied edition's contents pages."""

import argparse
import json
import re
from pathlib import Path

from pypdf import PdfReader


def build_map(pdf_path: str, through: int = 78) -> list[dict]:
    reader = PdfReader(pdf_path)
    entries = {}
    # Contents pages for this particular PDF edition are physical pages 10–20.
    for page in reader.pages[9:20]:
        lines = (page.extract_text() or "").splitlines()
        for index, line in enumerate(lines):
            match = re.match(r"\s*(?:[ivxlcdm]+[ \t]+)?(\d{1,3})[ \t]+\S", line, re.I)
            if not match:
                continue
            number = int(match[1])
            if not 1 <= number <= through + 1:
                continue
            for extra in range(3):
                candidate = " ".join(lines[index:index + extra + 1])
                leader = re.search(r"\.{3,}\s*(\d+)\s*$", candidate)
                if leader:
                    title = re.sub(
                        r"^\s*(?:[ivxlcdm]+[ \t]+)?\d+\s+", "",
                        candidate[:leader.start()], flags=re.I,
                    )
                    title = " ".join(title.split())
                    # The PDF's text layer inserts spaces inside these words.
                    title = re.sub(r"\bW (eakness|eight)\b", r"W\1", title)
                    title = re.sub(r"\bV omiting\b", "Vomiting", title)
                    entries[number] = (title, int(leader[1]))
                    break
                if index + extra + 1 < len(lines) and re.match(
                    r"\s*\d+[ \t]+\S", lines[index + extra + 1]
                ):
                    break
    missing = [number for number in range(1, through + 2) if number not in entries]
    if missing:
        raise ValueError(f"Contents could not be parsed for chapters: {missing}")
    # In this edition printed page 1 is PDF page 47.
    offset = 46
    result = []
    for number in range(1, through + 1):
        title, printed = entries[number]
        next_printed = entries[number + 1][1]
        if next_printed < printed:
            raise ValueError(f"Chapter pages are not increasing at chapter {number}: {printed}, {next_printed}.")
        result.append({
            "chapter": number,
            "title": title,
            "start_page": printed + offset,
            # A chapter may begin partway down the next chapter's first page.
            "end_page": min(next_printed + offset, 636) if through == 78 else next_printed + offset,
        })
    return result


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("pdf")
    parser.add_argument("--through", type=int, default=78)
    parser.add_argument("--output", type=Path, default=Path(__file__).with_name("harrison_chapters.json"))
    args = parser.parse_args()
    args.output.write_text(json.dumps(build_map(args.pdf, args.through), indent=2, ensure_ascii=False) + "\n")
