CREATE TABLE flights (
    id TEXT PRIMARY KEY,
    origin TEXT NOT NULL,
    destination TEXT NOT NULL,
    out_depart TEXT NOT NULL,
    out_arrive TEXT NOT NULL,
    return_depart TEXT NOT NULL,
    return_arrive TEXT NOT NULL,
    seats INTEGER NOT NULL,
    fare_minor INTEGER NOT NULL,
    currency TEXT NOT NULL,
    unit TEXT NOT NULL
);

CREATE TABLE hotels (
    id TEXT PRIMARY KEY,
    destination TEXT NOT NULL,
    available_from TEXT NOT NULL,
    available_until TEXT NOT NULL,
    rooms INTEGER NOT NULL,
    capacity INTEGER NOT NULL,
    nightly_minor INTEGER NOT NULL,
    currency TEXT NOT NULL,
    unit TEXT NOT NULL
);

CREATE TABLE tours (
    id TEXT PRIMARY KEY,
    destination TEXT NOT NULL,
    name TEXT NOT NULL,
    category TEXT NOT NULL,
    start TEXT NOT NULL,
    end TEXT NOT NULL,
    places INTEGER NOT NULL,
    price_minor INTEGER NOT NULL,
    currency TEXT NOT NULL,
    unit TEXT NOT NULL
);

CREATE TABLE exchange_rates (
    source TEXT NOT NULL,
    target TEXT NOT NULL,
    rate TEXT NOT NULL,
    version TEXT NOT NULL,
    PRIMARY KEY (source, target)
);