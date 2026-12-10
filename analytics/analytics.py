"""
Operational analytics for the CoalIntel AI dashboard.

All functions operate on plain document dictionaries so the API layer can
reuse the same calculations without coupling analytics to the database.
"""

FILE_TYPE_LABELS = {
    "pdf": "PDF", "xlsx": "Excel", "xls": "Excel", "csv": "CSV",
    "png": "Images", "jpg": "Images", "jpeg": "Images",
    "docx": "Word", "txt": "Text",
}


def category_distribution(documents: list) -> dict:
    counts = {}
    for d in documents:
        category = d.get("category") or "Unclassified"
        counts[category] = counts.get(category, 0) + 1
    return counts


def file_type_distribution(documents: list) -> dict:
    counts = {}
    for d in documents:
        label = FILE_TYPE_LABELS.get(str(d.get("file_type", "")).lower(), "Other")
        counts[label] = counts.get(label, 0) + 1
    return counts


def production_trend(documents: list) -> list:
    """Total extracted production summed by year."""
    totals = {}
    for d in documents:
        fields = d.get("extracted_fields") or {}
        year = fields.get("Year")
        prod = fields.get("Production")
        if year and prod:
            try:
                y = int(year)
                p = float(str(prod).replace(",", ""))
                totals[y] = totals.get(y, 0) + p
            except (ValueError, TypeError):
                continue
    return [{"year": y, "production": totals[y]} for y in sorted(totals)]


def dashboard_summary(documents: list) -> dict:
    total_docs = len(documents)
    avg_confidence = (
        round(sum(float(d.get("confidence", 0)) for d in documents) / total_docs * 100, 1)
        if total_docs else 0.0
    )
    return {
        "total_documents": total_docs,
        "avg_extraction_confidence": avg_confidence,
        "category_distribution": category_distribution(documents),
        "file_type_distribution": file_type_distribution(documents),
        "production_trend": production_trend(documents),
    }
