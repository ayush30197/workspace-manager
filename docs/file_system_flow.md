```mermaid
sequenceDiagram
    participant UI
    participant API
    participant DB
    participant COS

    UI->>API: Create student workspace (student_id, gender)
    API->>DB: create root folder
    API->>DB: create default hierarchy (male/female)
    API-->>UI: workspace ready

    UI->>API: Create folder (parent_id, name)
    API->>DB: insert folder
    API-->>UI: folder created

    UI->>API: Upload file (folder_id, file_name)

    API->>DB: check existing file in folder
    
    alt file exists
        API->>DB: generate version (test1.pdf)
    else new file
        API->>DB: use original name
    end

    API->>DB: create file record
    API->>API: generate object_key from folder path

    API-->>UI: start upload (session_id)

    UI->>COS: upload (same upload flow as before)

    API->>DB: link file → upload_session → object_key
```