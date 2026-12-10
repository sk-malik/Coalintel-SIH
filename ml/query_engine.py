"""
Answers natural-language questions over the uploaded document set.

No external LLM/API is used (per the project's "no paid APIs" constraint).
Two strategies, tried in order:

  1. If the query mentions a mine name that appears in extracted document
     fields, filter to that mine's documents and build a Year->Production
     trend table + a short insight sentence -- this is what powers the
     "Bina mine 2020-2025 trend" style query shown in the reference mockup.

  2. Otherwise, fall back to TF-IDF + cosine-similarity search across all
     document text, returning the best-matching sentence(s) as the answer.

Every answer includes `sources` (filename + page) so the frontend can show
citations, matching the "Sources" panel in the AI Query screen.
"""

import re

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


def _find_mentioned_mine(query: str, known_mines: list) -> str | None:
    query_lower = query.lower()
    for mine in known_mines:
        if mine.lower() in query_lower:
            return mine
    # fall back to matching just the first word of a mine name (e.g. "Bina" -> "Bina Coal Mine")
    for mine in known_mines:
        first_word = mine.split()[0].lower()
        if len(first_word) > 3 and first_word in query_lower:
            return mine
    return None


def _split_sentences(text: str) -> list:
    """Split extracted text into whole sentences.

    PDF text arrives with hard line wraps in the middle of sentences, while
    title/header lines are short and carry no ending punctuation. So: a long
    line without ending punctuation is a wrapped line (join it with the next
    one); a short line without punctuation is a heading (keep it separate so
    it doesn't get glued onto the next real sentence)."""
    lines = [ln.strip() for ln in text.strip().splitlines() if ln.strip()]
    chunks, buf = [], ""
    for line in lines:
        buf = f"{buf} {line}" if buf else line
        ends_sentence = buf[-1] in ".!?:"
        is_wrapped_line = len(line) >= 60 and not ends_sentence
        if not is_wrapped_line:
            chunks.append(buf)
            buf = ""
    if buf:
        chunks.append(buf)

    sentences = []
    for chunk in chunks:
        sentences.extend(s.strip() for s in re.split(r"(?<=[.!?])\s+", chunk) if s.strip())
    return sentences


def _best_matching_snippet(query: str, text: str, max_sentences: int = 2) -> str:
    sentences = _split_sentences(text)
    query_terms = set(re.findall(r"\w+", query.lower()))
    scored = []
    for idx, s in enumerate(sentences):
        s_terms = set(re.findall(r"\w+", s.lower()))
        overlap = len(query_terms & s_terms)
        if overlap:
            scored.append((overlap, idx, s))
    if scored:
        # take the best-scoring sentences, then present them in reading order
        best = sorted(scored, key=lambda x: -x[0])[:max_sentences]
        best.sort(key=lambda x: x[1])
        return " ".join(s for _, _, s in best)
    return sentences[0][:300] if sentences else ""


def _mine_trend_answer(mentioned_mine: str, documents: list) -> dict:
    matched = [d for d in documents if d["extracted_fields"].get("Mine") == mentioned_mine]

    trend_points = []
    for d in matched:
        year = d["extracted_fields"].get("Year")
        prod = d["extracted_fields"].get("Production")
        if year and prod:
            try:
                trend_points.append({
                    "year": int(year),
                    "production": float(str(prod).replace(",", "")),
                })
            except ValueError:
                continue
    trend_points.sort(key=lambda p: p["year"])

    insights = []
    if len(trend_points) >= 2:
        first, last = trend_points[0], trend_points[-1]
        change_pct = ((last["production"] - first["production"]) / first["production"] * 100
                      if first["production"] else 0)
        direction = "increased" if change_pct >= 0 else "decreased"
        insights.append(
            f"Production {direction} by {abs(change_pct):.1f} percent from "
            f"{first['year']} to {last['year']}."
        )
        peak = max(trend_points, key=lambda p: p["production"])
        insights.append(f"Peak recorded production was in {peak['year']}.")

    answer = f"Found {len(matched)} document(s) referencing {mentioned_mine}."
    if trend_points:
        trend_text = ", ".join(f"{p['year']}: {p['production']:.2f}" for p in trend_points)
        answer += f" Production trend -> {trend_text}."

    sources = [{"filename": d["filename"], "page": d["source_page"]} for d in matched]
    confidence = round(min(0.95, 0.5 + 0.1 * len(matched)), 2)

    return {
        "answer": answer,
        "confidence": confidence,
        "sources": sources,
        "trend": trend_points or None,
        "insights": insights,
    }


def _similarity_search_answer(query: str, documents: list) -> dict:
    texts = [d["text"] for d in documents]
    vectorizer = TfidfVectorizer(stop_words="english", max_features=3000)
    matrix = vectorizer.fit_transform(texts + [query])
    query_vec = matrix[-1]
    doc_vecs = matrix[:-1]
    similarities = cosine_similarity(query_vec, doc_vecs)[0]

    ranked_idx = np.argsort(similarities)[::-1][:3]
    top_matches = [(documents[i], similarities[i]) for i in ranked_idx if similarities[i] > 0]

    if not top_matches:
        return {
            "answer": "I couldn't find a document relevant to that question in the uploaded set.",
            "confidence": 0.0,
            "sources": [],
            "trend": None,
            "insights": [],
        }

    best_doc, best_score = top_matches[0]
    snippet = _best_matching_snippet(query, best_doc["text"])
    sources = [{"filename": d["filename"], "page": d["source_page"]} for d, _ in top_matches]

    return {
        "answer": snippet,
        "confidence": round(float(best_score), 2),
        "sources": sources,
        "trend": None,
        "insights": [],
    }


def answer_query(query: str, documents: list) -> dict:
    """documents: list of dicts with keys id, filename, text, source_page,
    category, extracted_fields (as produced by backend/extraction.py + DB rows)."""
    if not documents:
        return {
            "answer": "No documents have been uploaded yet, so there's nothing to search.",
            "confidence": 0.0,
            "sources": [],
            "trend": None,
            "insights": [],
        }

    known_mines = sorted({
        d["extracted_fields"].get("Mine") for d in documents if d["extracted_fields"].get("Mine")
    })
    mentioned_mine = _find_mentioned_mine(query, known_mines)

    if mentioned_mine:
        return _mine_trend_answer(mentioned_mine, documents)

    return _similarity_search_answer(query, documents)
