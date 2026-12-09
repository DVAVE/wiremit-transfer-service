CREATE TABLE customers (
    id         BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    name       VARCHAR(100) NOT NULL,
    email      VARCHAR(255) NOT NULL UNIQUE,
    phone      VARCHAR(20)  NOT NULL,
    created_at TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP
);

CREATE TABLE recipients (
    id          BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id BIGINT       NOT NULL,
    name        VARCHAR(100) NOT NULL,
    phone       VARCHAR(20)  NOT NULL,
    created_at  TIMESTAMPTZ  NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_recipients_customer
        FOREIGN KEY (customer_id) REFERENCES customers(id),

    -- Lets transfers check that a recipient belongs to the same customer.
    CONSTRAINT uq_recipient_customer UNIQUE (id, customer_id)
);

CREATE TABLE transfers (
    id           BIGINT GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    customer_id  BIGINT         NOT NULL,
    recipient_id BIGINT         NOT NULL,
    amount       NUMERIC(12, 2) NOT NULL,
    fee          NUMERIC(12, 2) NOT NULL,
    total        NUMERIC(12, 2) NOT NULL,
    status       VARCHAR(10)    NOT NULL DEFAULT 'PENDING',
    created_at   TIMESTAMPTZ    NOT NULL DEFAULT CURRENT_TIMESTAMP,

    CONSTRAINT fk_transfers_customer
        FOREIGN KEY (customer_id) REFERENCES customers(id),

    -- Recipient must belong to the same customer making the transfer.
    CONSTRAINT fk_transfers_recipient_customer
        FOREIGN KEY (recipient_id, customer_id)
        REFERENCES recipients(id, customer_id),

    CONSTRAINT chk_transfer_amount CHECK (amount BETWEEN 10.00 AND 1000.00),
    CONSTRAINT chk_transfer_fee    CHECK (fee >= 0),
    CONSTRAINT chk_transfer_total  CHECK (total = amount + fee),
    CONSTRAINT chk_transfer_status
        CHECK (status IN ('PENDING', 'PAID', 'FAILED', 'CANCELLED'))
);

CREATE INDEX idx_recipients_customer_id ON recipients(customer_id);
CREATE INDEX idx_transfers_customer_id  ON transfers(customer_id);
CREATE INDEX idx_transfers_status_created_at
    ON transfers(status, created_at DESC);