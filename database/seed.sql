-- Sample data (fictional, not real customers)
TRUNCATE transfers, recipients, customers RESTART IDENTITY CASCADE;

INSERT INTO customers (name, email, phone) VALUES
    ('Tendai Moyo',     'tendai.moyo@example.com',     '+263771000001'),
    ('Chipo Ncube',     'chipo.ncube@example.com',     '+263772000002'),
    ('Farai Dube',      'farai.dube@example.com',      '+263773000003'),
    ('Nomsa Sibanda',   'nomsa.sibanda@example.com',   '+263774000004'),  -- never sends a transfer
    ('Rutendo Chikwanha','rutendo.chikwanha@example.com','+263775000005'); -- never sends a transfer

INSERT INTO recipients (customer_id, name, phone) VALUES
    (1, 'Grace Moyo',     '+263781000001'),
    (1, 'Blessing Chuma', '+263781000002'),
    (2, 'Thabo Ncube',    '+263782000003'),
    (2, 'Ruvimbo Zulu',   '+263782000004'),
    (3, 'Kudzai Dube',    '+263783000005');

INSERT INTO transfers
    (customer_id, recipient_id, amount, fee, total, status, created_at) VALUES
    (1, 1,  100.00,  3.00,  103.00, 'PAID',      NOW() - INTERVAL '40 days'),
    (1, 2,   50.00,  2.00,   52.00, 'PAID',      NOW() - INTERVAL '5 hours'),
    (1, 1,  250.00,  7.50,  257.50, 'PENDING',   NOW() - INTERVAL '3 hours'),
    (2, 3,   10.00,  2.00,   12.00, 'FAILED',    NOW() - INTERVAL '6 hours'),
    (2, 4,  500.00, 15.00,  515.00, 'PAID',      NOW() - INTERVAL '8 hours'),
    (2, 3,   66.67,  2.00,   68.67, 'PENDING',   NOW() - INTERVAL '20 minutes'),
    (3, 5, 1000.00, 30.00, 1030.00, 'CANCELLED', NOW() - INTERVAL '4 hours'),
    (3, 5,   75.00,  2.25,   77.25, 'PENDING',   NOW() - INTERVAL '2 hours'),
    (3, 5,   20.00,  2.00,   22.00, 'PAID',      NOW() - INTERVAL '50 days'),
    (1, 2,  150.00,  4.50,  154.50, 'PENDING',   NOW() - INTERVAL '90 minutes'),
    (2, 4,  300.00,  9.00,  309.00, 'PAID',      NOW() - INTERVAL '35 days'),
    (3, 5,  400.00, 12.00,  412.00, 'FAILED',    NOW() - INTERVAL '7 hours');