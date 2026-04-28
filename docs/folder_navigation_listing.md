```mermaid
sequenceDiagram
    participant UI
    participant API
    participant DB

    UI->>API: GET /folders/{id}
    API->>DB: fetch child folders + files
    API-->>UI: list response
```