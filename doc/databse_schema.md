```mermaid
erDiagram
    FLIGHTS {
        TEXT id PK
        TEXT origin
        TEXT destination
        TEXT out_depart
        TEXT out_arrive
        TEXT return_depart
        TEXT return_arrive
        INTEGER seats
        INTEGER fare_minor
        TEXT currency
        TEXT unit
    }

    HOTELS {
        TEXT id PK
        TEXT destination
        TEXT available_from
        TEXT available_until
        INTEGER rooms
        INTEGER capacity
        INTEGER nightly_minor
        TEXT currency
        TEXT unit
    }

    TOURS {
        TEXT id PK
        TEXT destination
        TEXT name
        TEXT category
        TEXT start
        TEXT end
        INTEGER places
        INTEGER price_minor
        TEXT currency
        TEXT unit
    }

    EXCHANGE_RATES {
        TEXT source PK
        TEXT target PK
        TEXT rate
        TEXT version
    }

    FLIGHTS }o..o{ EXCHANGE_RATES : "currency to source"
    HOTELS }o..o{ EXCHANGE_RATES : "currency to source"
    TOURS }o..o{ EXCHANGE_RATES : "currency to source"
```