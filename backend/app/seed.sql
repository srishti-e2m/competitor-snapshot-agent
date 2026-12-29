INSERT INTO runs (id, company, status) VALUES (1, 'Demo Co (fictional seed data)', 'done') ON CONFLICT DO NOTHING;
SELECT setval('runs_id_seq', (SELECT max(id) FROM runs));
INSERT INTO snapshots (run_id, data) VALUES (1, '{"offer":[{"text":"Sample claim, not real research","source":"https://example.com","evidence":"sample"}],"pricing":[],"audience":[],"news":[],"gaps":["This is seed data"]}') ON CONFLICT DO NOTHING;
