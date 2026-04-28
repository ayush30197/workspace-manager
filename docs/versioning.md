```mermaid
sequenceDiagram
    participant API
    participant DB

    API->>DB: check file with same name in folder

    alt exists
        API->>DB: find max version
        API->>API: generate next version name
        API->>DB: insert new file record
    else
        API->>DB: insert new file record
    end
```