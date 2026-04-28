```mermaid
sequenceDiagram
    participant UI
    participant API as FastAPI
    participant DB
    participant COS as IBM COS

    UI->>API: POST /uploads/init (fingerprint, folder_id)
    API->>DB: check existing session (fingerprint)
    
    alt existing session found
        API-->>UI: return existing session_id
    else new upload
        API->>COS: create multipart upload
        API->>DB: insert upload_session
        API-->>UI: return session_id
    end

    UI->>API: GET /uploads/{session_id}/status
    API->>DB: fetch uploaded parts
    API-->>UI: [uploaded_parts]

    loop parallel workers (3x)
        UI->>API: POST /part-url (part_number)
        API-->>UI: signed URL

        UI->>COS: PUT chunk

        alt success
            UI->>API: POST /part-complete
            API->>COS: list_parts
            API->>DB: insert upload_part
        else failure
            UI->>UI: retry with backoff
        end
    end

    UI->>API: POST /complete
    API->>DB: fetch all parts
    API->>COS: complete multipart upload
    API->>DB: mark COMPLETED
    API-->>UI: success
```