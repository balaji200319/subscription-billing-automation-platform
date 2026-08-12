ER Diagram (Mermaid)

This is a textual Mermaid ER diagram that can be rendered in many Markdown viewers or converted to an image using mermaid-cli.

```mermaid
erDiagram
    USERS ||--o{ USER_ROLES : has
    ROLES ||--o{ USER_ROLES : includes
    ROLES ||--o{ ROLE_PERMISSIONS : has
    PERMISSIONS ||--o{ ROLE_PERMISSIONS : includes

    USERS ||--o{ LOGIN_HISTORY : records
    USERS ||--o{ DEVICES : owns
    USERS ||--o{ API_KEYS : owns

    CUSTOMERS ||--o{ SUBSCRIPTIONS : has
    PLANS ||--o{ SUBSCRIPTIONS : used_by
    SUBSCRIPTIONS ||--o{ BILLING_CYCLES : has
    SUBSCRIPTIONS ||--o{ INVOICES : produces
    CUSTOMERS ||--o{ INVOICES : billed_to

    INVOICES ||--o{ INVOICE_ITEMS : contains
    INVOICES ||--o{ PAYMENTS : receives
    PAYMENTS ||--o{ PAYMENT_RETRIES : has

    CUSTOMERS ||--o{ CUSTOMER_NOTES : has
    CUSTOMERS ||--o{ CUSTOMER_DOCUMENTS : has
    CUSTOMERS ||--o{ ACTIVITY_TIMELINE : has
    TAGS ||--o{ CUSTOMER_TAG_REL : links
    CUSTOMERS ||--o{ CUSTOMER_TAG_REL : links

    EMAIL_LOGS ||--o{ AUDIT_LOGS : logs

    API_KEYS {
      UUID id PK
      string key
      string description
      UUID owner_id FK
      boolean active
      boolean revoked
      datetime created_at
      datetime last_used_at
    }

    USERS {
      UUID id PK
      string email
    }

    CUSTOMERS {
      UUID id PK
      string name
      string email
    }

    PLANS {
      UUID id PK
      string name
      decimal price
    }

    SUBSCRIPTIONS {
      UUID id PK
      UUID customer_id FK
      UUID plan_id FK
      string status
    }

    INVOICES {
      UUID id PK
      string invoice_number
      UUID customer_id FK
      decimal total
    }
```

How to render
-------------
- Use online Mermaid live editors, VS Code mermaid preview, or mermaid-cli to render to PNG/SVG:
  npm i -g @mermaid-js/mermaid-cli
  mmdc -i diagram.mmd -o diagram.png

Notes
-----
- This is a high-level diagram for documentation. For full ER export use tools such as SchemaSpy, pgModeler, or generate diagrams from SQLAlchemy metadata.