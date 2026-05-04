# Простий контент-пайплайн

Це дуже простий multi-agent проєкт для створення контенту для блогу або соціальних мереж.

У проєкті є 3 агенти:

- `strategist` створює контент-план
- `writer` пише драфт
- `editor` перевіряє драфт і може попросити переписати текст

Код навмисно спрощений. Тут немає ACP, MCP, складного RAG-сховища або додаткового supervisor-шару.

## Що робить проєкт

1. Користувач вводить brief
2. Strategist створює план
3. Користувач підтверджує план
4. Writer створює драфт
5. Editor перевіряє драфт
6. Якщо потрібно, writer переписує текст
7. Фінальний контент зберігається у `.md` файл

## Архітектура

Основний патерн:

- Prompt Chaining: `strategist -> writer`
- Evaluator-Optimizer: `writer <-> editor`

Human-in-the-loop розміщений між strategist і writer.

```mermaid
flowchart LR
    A["User Brief"] --> B["Strategist"]
    B --> C["User Approves Plan"]
    C --> D["Writer"]
    D --> E["Editor"]
    E -->|revision needed| D
    E -->|approved or limit reached| F["Save Markdown"]
```

## Ролі та інструменти

### Content Strategist (Planning)

Роль: отримує brief, досліджує тему і створює контент-план.

Інструменти:

- DuckDuckGo Search через `web_search()` - тренди, конкурентний контекст і підказки по темі
- локальний RAG через `simple_rag_search()` - `style guide`, brand description і приклади контенту з `data/`
- LLM structured output - повертає `ContentPlan`

### Writer (Execution)

Роль: пише статтю або пост за підтвердженим планом, враховує feedback редактора під час ревізій.

Інструменти:

- DuckDuckGo Search через `web_search()` - додаткові факти і статистика для драфту
- LLM text generation - повертає готовий текст

Готовий контент зберігається через File System helper `save_markdown()`, але це робиться на рівні CLI-пайплайна в [main.py](/Users/ihor/www/homework/main.py), після завершення роботи writer/editor циклу.

### Editor (Assurance)

Роль: рев'ює контент за tone, фактичною точністю, структурою і відповідністю плану.

Інструменти:

- DuckDuckGo Search через `web_search()` - fact-check контекст
- LLM structured output - повертає `EditFeedback`

## Файли

- [main.py](/Users/ihor/www/homework/main.py) - простий CLI-застосунок
- [content_agents.py](/Users/ihor/www/homework/content_agents.py) - три прості агенти
- [workflow.py](/Users/ihor/www/homework/workflow.py) - LangGraph-цикл для writer і editor
- [models.py](/Users/ihor/www/homework/models.py) - pydantic-моделі
- [simple_tools.py](/Users/ihor/www/homework/simple_tools.py) - простий пошук, локальний RAG і збереження файлів
- [judge.py](/Users/ihor/www/homework/judge.py) - helper для LLM-as-a-Judge тестів

## Локальні RAG-дані

Прості бренд-документи потрібно класти в папку `data/`.

У проєкті вже є:

- style guide
- brand description
- example posts

Strategist читає ці файли через дуже простий текстовий пошук.

## Вивід моделі в консоль

Перед кожним викликом агента CLI показує, яка модель використовується:

```text
[agent:strategist] model: gpt-4o-mini
[agent:writer] model: gpt-4o-mini
[agent:editor] model: gpt-4o-mini
```

Назва моделі береться з `OPENAI_MODEL` або з дефолтного значення `gpt-4o-mini` у [settings.py](/Users/ihor/www/homework/settings.py).

## Моніторинг

Langfuse підтримується у спрощеному вигляді.

Якщо задані ці env-змінні, callbacks підключаються автоматично:

- `LANGFUSE_BASE_URL`
- `LANGFUSE_PUBLIC_KEY`
- `LANGFUSE_SECRET_KEY`

Кожен виклик агента можна побачити в Langfuse з metadata:

- назва агента
- input/output
- цикл ревізій

## Запуск

```bash
source venv/bin/activate
python main.py
```

Якщо у вашій оболонці `python` вказує на Python 2, запускайте застосунок явно через:

```bash
./venv/bin/python main.py
```

Застосунку також потрібен `OPENAI_API_KEY` у змінних середовища або у `.env` файлі.

Опційно можна перевизначити модель:

```bash
OPENAI_MODEL=gpt-4o-mini ./venv/bin/python main.py
```

## Тести

```bash
pytest
```

Unit-тести використовують fake agents, тому вони запускаються без доступу до мережі.

## Приклад brief

- Topic: AI for small business marketing
- Target audience: founders
- Channel: LinkedIn
- Tone: clear and professional
- Word count: 300
