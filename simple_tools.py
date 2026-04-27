from __future__ import annotations

from pathlib import Path

from ddgs import DDGS


def load_brand_docs(data_dir: str) -> str:
    # Зчитуємо всі markdown-файли з папки data/ в один текстовий корпус.
    # Це найпростіший спосіб дати агентам локальний контекст без бази даних.
    folder = Path(data_dir)
    if not folder.exists():
        return "No local brand docs found."

    parts: list[str] = []
    for file_path in sorted(folder.glob("*.md")):
        text = file_path.read_text(encoding="utf-8")
        parts.append(f"# {file_path.name}\n{text}")
    return "\n\n".join(parts) if parts else "No local brand docs found."


def simple_rag_search(query: str, data_dir: str) -> str:
    # Це не "справжній" RAG у сучасному сенсі, а спрощений пошук:
    # беремо всі локальні документи і шукаємо фрагменти,
    # де зустрічаються слова з запиту.
    docs = load_brand_docs(data_dir)
    if docs == "No local brand docs found.":
        return docs

    # Відсікаємо дуже короткі слова, щоб трохи зменшити шум.
    query_words = {word.lower() for word in query.split() if len(word) > 3}
    hits: list[str] = []

    for chunk in docs.split("\n\n"):
        lowered = chunk.lower()
        if any(word in lowered for word in query_words):
            hits.append(chunk.strip())

    if not hits:
        return "No close matches in local brand docs."

    # Обмежуємо кількість фрагментів, щоб промпт не розростався безконтрольно.
    return "\n\n".join(hits[:4])


def web_search(query: str) -> str:
    # Обгортка над DuckDuckGo Search.
    # Повертаємо не сирий JSON, а вже спрощений текст для вставки в промпт.
    try:
        results = DDGS().text(query, max_results=3)
    except Exception as error:
        return f"Search failed: {error}"

    lines: list[str] = []
    for item in results:
        title = item.get("title", "No title")
        body = item.get("body", "No snippet")
        url = item.get("href", "No url")
        lines.append(f"- {title}\n  {body}\n  {url}")

    return "\n".join(lines) if lines else "No search results."


def save_markdown(path: str, content: str) -> str:
    # Перед записом гарантуємо, що цільова директорія існує,
    # щоб збереження не падало через відсутню папку result/.
    file_path = Path(path)
    file_path.parent.mkdir(parents=True, exist_ok=True)
    file_path.write_text(content, encoding="utf-8")
    return str(file_path)
