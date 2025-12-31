-- =========================
-- Tables
-- =========================

CREATE TABLE products (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    category TEXT,
    price REAL NOT NULL
);

CREATE TABLE orders (
    id INTEGER PRIMARY KEY,
    product_id INTEGER NOT NULL,
    quantity INTEGER NOT NULL,
    order_date TEXT NOT NULL,
    FOREIGN KEY (product_id) REFERENCES products(id)
);

-- =========================
-- Sample Data
-- =========================

INSERT INTO products (id, name, category, price) VALUES
(1, 'Wireless Mouse', 'Electronics', 25.00),
(2, 'Mechanical Keyboard', 'Electronics', 120.00),
(3, 'USB-C Charger', 'Accessories', 30.00),
(4, 'Noise Cancelling Headphones', 'Electronics', 200.00),
(5, 'Laptop Stand', 'Accessories', 45.00);

INSERT INTO orders (product_id, quantity, order_date) VALUES
-- April
(1, 2, '2024-04-10'),
(2, 1, '2024-04-15'),
(3, 3, '2024-04-20'),

-- May
(1, 5, '2024-05-02'),
(3, 10, '2024-05-05'),
(3, 7, '2024-05-12'),
(2, 2, '2024-05-18'),
(4, 1, '2024-05-20'),
(1, 4, '2024-05-25'),

-- June
(5, 3, '2024-06-01'),
(1, 2, '2024-06-03'),
(4, 2, '2024-06-10');

