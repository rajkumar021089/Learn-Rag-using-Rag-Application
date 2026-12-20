"""Offline, provenance-preserving corpus chunking. No embedding or index calls."""

from __future__ import annotations

from collections import Counter, defaultdict
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re


TOKEN = re.compile(r"\w+|[^\w\s]", re.UNICODE)
PAGE = re.compile(r"^--- PAGE (\d+) ---\s*$", re.MULTILINE)
TIME = re.compile(r"^\d{2}:\d{2}:\d{2}$")
SCHEMA = {"chunk_id", "source", "topic", "heading", "page", "level",
          "parent_id", "text", "token_count"}
COUNT_METHOD = "unicode word-or-punctuation tokens (offline; not model BPE)"


def token_count(text: str) -> int:
    return len(TOKEN.findall(text))


def stable_id(prefix: str, *values: str) -> str:
    # Content identifiers only; this is not a security mechanism.
    digest = hashlib.sha256("\0".join(values).encode()).hexdigest()[:20]
    return f"{prefix}_{digest}"


@dataclass(frozen=True)
class Unit:
    text: str
    heading: str
    page: int | None = None
    timestamp: str | None = None
    speaker: str | None = None
    end_timestamp: str | None = None
    additional_speakers: tuple[str, ...] = ()


def is_heading(text: str) -> bool:
    text = text.strip()
    if not text or len(text) > 100 or len(text.splitlines()) > 2:
        return False
    if re.search(r"[.!?;]$", text) or not re.search(r"[A-Za-z]", text):
        return False
    if re.search(r"(?:THE GEN|HANDBOOK SERIES|READING TIME|DIFFICULTY|^PAGE\s+\d|^WEEK\s+\d|^CHUNK\s+\d)", text, re.I):
        return False
    words = text.split()
    return 2 <= len(words) <= 12 and (text.isupper() or text.istitle()
                                     or bool(re.match(r"^#{1,6}\s+", text)))


def document_units(text: str, page: int, heading: str) -> list[Unit]:
    """Keep paragraph/block layout, and attach condition/example continuations."""
    units: list[Unit] = []
    pending: list[str] = []
    for block in re.split(r"\n\s*\n", text.strip()):
        block = block.strip()
        if not block:
            continue
        if is_heading(block):
            pending.append(block)
            continue
        if pending:
            heading = " / ".join(pending)
            block = "\n".join(pending) + "\n\n" + block
            pending = []
        continuation = re.match(
            r"^(?:condition|example|for example|for instance|unless|provided that|if\b)",
            block, re.IGNORECASE,
        )
        if continuation and units and units[-1].heading == heading:
            last = units.pop()
            units.append(Unit(last.text + "\n\n" + block, heading, page))
        else:
            units.append(Unit(block, heading, page))
    if pending:
        # Preserve trailing headings without emitting a standalone heading chunk.
        suffix = "\n".join(pending)
        if units:
            last = units.pop()
            units.append(Unit(last.text + "\n\n" + suffix, last.heading, page))
        else:
            units.append(Unit(suffix, heading, page))
    return units


def read_pdf(path: Path, topic: str) -> list[Unit]:
    import pymupdf

    units = []
    with pymupdf.open(path) as doc:
        if not len(doc) or doc.needs_pass:
            raise ValueError(f"Empty or encrypted PDF: {path.name}")
        for number, page in enumerate(doc, 1):
            blocks = page.get_text("blocks", sort=True)
            text = "\n\n".join(block[4].strip() for block in blocks
                               if block[6] == 0 and block[4].strip())
            if not text:
                raise ValueError(f"Missing page text: {path.name}, page {number}; OCR required")
            units.extend(document_units(text, number, topic))
    return units


def read_ocr(path: Path, topic: str) -> list[Unit]:
    text = path.read_text(encoding="utf-8-sig")
    markers = list(PAGE.finditer(text))
    numbers = [int(m.group(1)) for m in markers]
    if not markers or numbers != list(range(1, len(markers) + 1)):
        raise ValueError(f"Missing, duplicate, or unordered OCR page markers: {path.name}")
    if text[:markers[0].start()].strip():
        raise ValueError(f"Unexpected text before OCR page marker: {path.name}")
    units = []
    for i, marker in enumerate(markers):
        end = markers[i + 1].start() if i + 1 < len(markers) else len(text)
        body = text[marker.end():end].strip()
        if not body:
            raise ValueError(f"Empty OCR page {i + 1}: {path.name}")
        units.extend(document_units(body, i + 1, topic))
    return units


def read_transcript(path: Path, topic: str) -> list[Unit]:
    """Parse the corpus's text-followed-by-timestamp turns; retain speaker labels."""
    units = []
    pending = []
    speaker = None
    for line in path.read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if not line:
            continue
        if TIME.fullmatch(line):
            if pending:
                body = " ".join(pending)
                # Only remove entire filler turns, never alter conditions or examples.
                if body.casefold().strip(".! ,") not in {"um", "uh", "okay", "awesome"}:
                    units.append(Unit(body, topic, timestamp=line, speaker=speaker))
                pending = []
        elif re.fullmatch(r"[A-Z][a-z]+(?: [A-Z][a-z]+){1,3}", line):
            # Names occur directly after timestamps in these two exports.
            if not pending:
                speaker = line
            else:
                pending.append(line)
        else:
            pending.append(line)
    if pending:
        units.append(Unit(" ".join(pending), topic, speaker=speaker))
    # Couple a question to its following response where possible.
    coupled = []
    for unit in units:
        if coupled and coupled[-1].text.rstrip().endswith("?"):
            last = coupled.pop()
            coupled.append(Unit(last.text + "\n\n" + unit.text, topic,
                                timestamp=last.timestamp, speaker=last.speaker,
                                end_timestamp=unit.end_timestamp or unit.timestamp,
                                additional_speakers=tuple(sorted(set(
                                    last.additional_speakers + unit.additional_speakers +
                                    ((unit.speaker,) if unit.speaker else ()))))))
        else:
            coupled.append(unit)
    return coupled


def parent_groups(units: list[Unit], minimum: int, transcript: bool):
    """Merge undersized adjacent sections; keep heading changes as preferred breaks."""
    current, groups = [], []
    size = 0
    for unit in units:
        boundary = current and (unit.heading != current[-1].heading or
                               (transcript and unit.speaker != current[-1].speaker))
        if boundary and size >= minimum:
            groups.append(current)
            current, size = [], 0
        current.append(unit)
        size += token_count(unit.text)
    if current:
        if groups and size < minimum:
            groups[-1].extend(current)
        else:
            groups.append(current)
    yield from groups


def windows(text: str, boundaries: list[int], minimum: int, maximum: int, overlap: int):
    """Choose whole unit boundaries; split oversized units only as a last resort."""
    tokens = list(TOKEN.finditer(text))
    start = 0
    while start < len(tokens):
        end = min(start + maximum, len(tokens))
        if end < len(tokens):
            eligible = [b for b in boundaries if start + minimum <= b <= end]
            if eligible:
                target = start + (minimum + maximum) // 2
                end = min(eligible, key=lambda b: abs(b - target))
            else:
                # A shorter intact rule/condition/example is preferable to cutting it.
                shorter = [b for b in boundaries if start + overlap < b <= end]
                if shorter:
                    end = max(shorter)
            # Avoid a small final remainder when there is room to rebalance.
            if end not in boundaries and len(tokens) - end + overlap < minimum and len(tokens) > maximum:
                balanced = len(tokens) - minimum + overlap
                if start + minimum <= balanced <= start + maximum:
                    end = balanced
        a, b = tokens[start].start(), tokens[end - 1].end()
        yield a, b, text[a:b], end - start
        if end == len(tokens):
            break
        start = end - overlap


def chunk_units(units: list[Unit], source: str, topic: str, *, transcript=False,
                extraction_source: str | None = None):
    minimum, maximum, overlap = (400, 700, 80) if transcript else (500, 800, 100)
    chunks, parents = [], []
    for group_index, group in enumerate(parent_groups(units, minimum, transcript)):
        text = "\n\n".join(u.text for u in group)
        if not token_count(text):
            continue
        positions, boundaries, cursor, count = [], [], 0, 0
        for unit in group:
            positions.append((cursor, cursor + len(unit.text), unit))
            cursor += len(unit.text) + 2
            count += token_count(unit.text)
            boundaries.append(count)
        parent_id = stable_id("section", source, str(group_index), text)
        parent = {"parent_id": parent_id, "source": source, "topic": topic,
                  "heading": " / ".join(dict.fromkeys(u.heading for u in group)),
                  "pages": sorted({u.page for u in group if u.page is not None}),
                  "text": text, "token_count": token_count(text)}
        parents.append(parent)
        for a, b, body, size in windows(text, boundaries, minimum, maximum, overlap):
            touched = [u for left, right, u in positions if right > a and left < b]
            pages = sorted({u.page for u in touched if u.page is not None})
            headings = list(dict.fromkeys(u.heading for u in touched))
            chunk = {
                "chunk_id": stable_id("chunk", parent_id, str(a), body),
                "source": source, "topic": topic, "heading": " / ".join(headings),
                "page": pages[0] if pages else None, "pages": pages,
                "level": "mixed", "parent_id": parent_id, "text": body,
                "token_count": size, "token_count_method": COUNT_METHOD,
                "heading_path": headings, "extraction_source": extraction_source or source,
                "forced_split": not (token_count(text[:b]) in boundaries),
            }
            if transcript:
                times = [u.timestamp for u in touched if u.timestamp]
                ends = [u.end_timestamp or u.timestamp for u in touched if u.end_timestamp or u.timestamp]
                speakers = {name for u in touched for name in
                            ((u.speaker,) if u.speaker else ()) + u.additional_speakers}
                chunk.update(session=topic, speakers=sorted(speakers),
                             start_time=times[0] if times else None,
                             end_time=ends[-1] if ends else None)
            chunks.append(chunk)
    return chunks, parents


def shingles(text: str) -> set[tuple[str, ...]]:
    words = TOKEN.findall(text.casefold())
    return {tuple(words[i:i + 5]) for i in range(max(1, len(words) - 4))}


def deduplicate(chunks: list[dict], threshold: float = 0.92):
    """Conservative five-token Jaccard matching; preserve duplicate citations."""
    kept, signatures, removed = [], [], []
    inverted = defaultdict(set)
    for chunk in chunks:
        signature = shingles(chunk["text"])
        candidates = Counter(i for shingle in signature for i in inverted[shingle])
        duplicate = None
        for i, intersection in candidates.most_common():
            ratio = min(chunk["token_count"], kept[i]["token_count"]) / max(chunk["token_count"], kept[i]["token_count"])
            similarity = intersection / len(signature | signatures[i])
            if ratio >= 0.9 and similarity >= threshold:
                duplicate = i
                break
        if duplicate is None:
            index = len(kept)
            kept.append(chunk)
            signatures.append(signature)
            for shingle in signature:
                inverted[shingle].add(index)
        else:
            origin = {k: chunk[k] for k in ("chunk_id", "source", "page", "pages", "heading", "parent_id")}
            kept[duplicate].setdefault("duplicate_origins", []).append(origin)
            removed.append({"removed": chunk["chunk_id"], "kept": kept[duplicate]["chunk_id"], **origin})
    return kept, removed


def load_inventory(root: Path):
    """Use the explicit manifest allowlist, never index an unlisted project brief."""
    inventory = []
    for line in (root / "data/corpus_manifest.md").read_text(encoding="utf-8-sig").splitlines():
        if not line.startswith("| "):
            continue
        cells = [c.strip() for c in line.split("|")[1:-1]]
        if len(cells) < 6 or cells[1] not in {"PDF", "Transcript (TXT)"}:
            continue
        if "Included" not in cells or Path(cells[0]).name.casefold() == "project.pdf":
            continue
        name, kind, topic, ocr = cells[:4]
        relative = Path(name)
        if relative.is_absolute() or ".." in relative.parts:
            raise ValueError(f"Unsafe inventory path: {name}")
        folder = "pdfs" if kind == "PDF" else "transcripts"
        source = root / "data/raw" / folder / relative
        if not source.is_file() or source.stat().st_size > 100 * 1024 * 1024:
            raise ValueError(f"Missing or oversized source: {name}")
        ocr_path = root / "data/processed/ocr" / relative.with_suffix(".txt")
        if kind == "PDF" and ocr == "Yes":
            if cells[4] != "Done":
                raise ValueError(f"OCR is not Done: {name}")
            units = read_ocr(ocr_path, topic)
            # Validate the OCR page count against the original without extracting it.
            import pymupdf
            with pymupdf.open(source) as doc:
                if max(u.page for u in units) != len(doc):
                    raise ValueError(f"OCR page count mismatch: {name}")
            extraction = ocr_path.relative_to(root).as_posix()
            mode = "ocr"
        elif kind == "PDF":
            units, extraction, mode = read_pdf(source, topic), source.relative_to(root).as_posix(), "pdf"
        else:
            units, extraction, mode = read_transcript(source, topic), source.relative_to(root).as_posix(), "transcript"
        if not units:
            raise ValueError(f"No content in {name}")
        inventory.append((name, topic, units, extraction, mode))
    if not inventory:
        raise ValueError("No included corpus sources found")
    return inventory


def write_jsonl(path: Path, records: list[dict]):
    path.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records), encoding="utf-8")


def build_corpus(root: Path) -> dict:
    chunks, parents, modes, per_source = [], [], Counter(), {}
    for name, topic, units, extraction, mode in load_inventory(root):
        children, sections = chunk_units(units, name, topic, transcript=mode == "transcript",
                                         extraction_source=extraction)
        chunks.extend(children)
        parents.extend(sections)
        modes[mode] += 1
        per_source[name] = len(children)
    chunks, duplicates = deduplicate(chunks)
    counts = Counter(c["source"] for c in chunks)
    sizes = [c["token_count"] for c in chunks]
    for chunk in chunks:
        assert SCHEMA <= chunk.keys() and chunk["text"].strip()
        assert chunk["token_count"] == token_count(chunk["text"])
    report = {
        "total_chunks": len(chunks), "input_sources": dict(modes),
        "token_count_method": COUNT_METHOD, "chunks_per_source": {s: counts[s] for s in per_source},
        "before_dedup_per_source": per_source, "duplicates_removed": duplicates,
        "tokens": {"average": round(sum(sizes) / len(sizes), 2), "min": min(sizes), "max": max(sizes)},
        "empty_chunks": [],
        "short_chunks": [{"chunk_id": c["chunk_id"], "source": c["source"], "tokens": c["token_count"]}
                         for c in chunks if c["token_count"] < (400 if c["page"] is None else 500)],
        "forced_splits": sum(c["forced_split"] for c in chunks),
        "near_duplicate_threshold": 0.92,
        "parent_sections": len(parents),
        "notes": [
            "Overlap is 100 PDF/OCR tokens or 80 transcript tokens within a parent section; independent sections do not overlap.",
            "Short chunks retain intact units or section remainders; no padding or invented text is added.",
            "Headings and section groups are heuristic; OCR artifacts and PDF table/column reading order require review.",
            "Transcript timestamps are source turn labels, not word-aligned timings. Level mixed is an unclassified default.",
        ],
        "samples": [],
    }
    preferred = ["TGA-RAG-Handout-01-Beyond-Prompting.pdf",
                 "TGA-RAG-Handout-04-Chunking-Embedding-Retrieval (1).pdf",
                 "Rag_Evals_Handout.pdf", "Vectorless_vs_Vector_Retrieval_Handout.pdf",
                 "gen-academy-rag-session-1-transcript.txt"]
    for source in preferred:
        sample = next((c for c in chunks if c["source"] == source), None)
        if sample:
            report["samples"].append(sample)
    output = root / "data/processed"
    output.mkdir(parents=True, exist_ok=True)
    write_jsonl(output / "chunks.jsonl", chunks)
    write_jsonl(output / "parents.jsonl", parents)
    (output / "chunking_report.json").write_text(json.dumps(report, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    review = ["# Chunking Report", "", f"Total chunks: **{len(chunks)}**. Parent sections: **{len(parents)}**.",
              f"Tokens: average **{report['tokens']['average']}**, minimum **{min(sizes)}**, maximum **{max(sizes)}**.",
              f"Counting method: {COUNT_METHOD}.",
              f"Empty chunks: **0**. Below-target chunks: **{len(report['short_chunks'])}**. Near duplicates removed: **{len(duplicates)}**.",
              "", "## Chunks per source", "", "| Source | Chunks |", "| --- | ---: |"]
    review.extend(f"| {s} | {n} |" for s, n in report["chunks_per_source"].items())
    review += ["", "## Limitations", ""] + [f"- {note}" for note in report["notes"]]
    review += ["", "## Below-target chunks", "", "| Chunk ID | Source | Tokens |", "| --- | --- | ---: |"]
    review.extend(f"| {c['chunk_id']} | {c['source']} | {c['tokens']} |" for c in report["short_chunks"])
    review += ["", "## Five full sample chunks", ""]
    for sample in report["samples"]:
        review += [f"### {sample['chunk_id']}", "",
                   f"Source: {sample['source']}; pages: {sample['pages'] or 'transcript'}; tokens: {sample['token_count']}.",
                   f"Heading: {sample['heading']}", "", "```text", sample["text"], "```", ""]
    (output / "chunking_report.md").write_text("\n".join(review) + "\n", encoding="utf-8")
    manifest_path = root / "data/corpus_manifest.md"
    manifest = manifest_path.read_text(encoding="utf-8-sig").split("\n## Chunking status\n")[0].rstrip()
    status = ["", "", "## Chunking status", "",
              f"Generated {len(chunks)} retrievable chunks from {modes['pdf']} text PDFs, {modes['ocr']} OCR text files, and {modes['transcript']} transcripts.",
              f"Near duplicates removed: {len(duplicates)}; empty chunks: 0; below-target chunks: {len(report['short_chunks'])}.",
              "Source PDFs and OCR text remain unchanged. No embedding or indexing has been performed.",
              "Counts, token statistics, and five full samples: `data/processed/chunking_report.md`.",
              "Full parent sections: `data/processed/parents.jsonl`; children: `data/processed/chunks.jsonl`.",
              f"Token counts use {COUNT_METHOD}.", "", "| Source | Chunks |", "| --- | ---: |"]
    status.extend(f"| {s} | {n} |" for s, n in report["chunks_per_source"].items())
    manifest_path.write_text(manifest + "\n".join(status) + "\n", encoding="utf-8")
    return report
