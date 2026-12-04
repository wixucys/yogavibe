# Архитектура

## CR-1 — путь создания заметки

```mermaid
flowchart LR
  U[Пользователь: кнопка или Enter] --> H[NotesScreen.handleAddNote — изменён]
  H --> V[addNote / validateNoteText]
  V -->|пусто| E[setError: видимое сообщение, без API]
  V -->|валидно| S[NotesService.createNote]
  S --> A[api.py POST /notes]
  A --> N[NoteService]
  N --> C[NoteCRUD]
  C --> D[(SQLite)]
```

Изменён frontend/src/screens/NotesScreen/NotesScreen.tsx: оба способа отправки
достигают существующей валидации. frontend/src/services/NotesService.ts,
backend/app/api.py, backend/app/services/note_service.py и backend/app/crud.py
сохраняют контракт. Ошибка не меняет ни локальный список, ни БД.
