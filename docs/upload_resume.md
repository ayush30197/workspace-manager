```mermaid
sequenceDiagram
    participant UI
    participant API
    participant DB

    UI->>API: POST /init (same fingerprint)
    API->>DB: find existing session
    API-->>UI: return existing session_id

    UI->>API: GET /status
    API->>DB: fetch uploaded parts
    API-->>UI: [1,2,3]

    UI->>UI: skip parts 1,2,3
    UI->>API: continue remaining parts
```