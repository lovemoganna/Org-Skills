import unittest
from metric_fixture_gate import evaluate

B3 = '''WITH cohort AS (
 SELECT DISTINCT user_id FROM rfi_requests WHERE reply_deadline < :as_of
), replied AS (
 SELECT DISTINCT user_id FROM rfi_requests
 WHERE replied_at IS NOT NULL AND replied_at <= :as_of
)
SELECT CAST(COUNT(DISTINCT r.user_id) AS REAL) / NULLIF(COUNT(DISTINCT c.user_id),0)
FROM cohort c LEFT JOIN replied r USING(user_id)'''
RFI = '''WITH eligible AS (SELECT user_id,replied_at FROM rfi_requests WHERE reply_deadline < :as_of)
SELECT 1.0*COUNT(DISTINCT CASE WHEN replied_at <= :as_of THEN user_id END)/NULLIF(COUNT(DISTINCT user_id),0) FROM eligible'''
SUPPORT = '''WITH eligible AS (SELECT * FROM tickets WHERE sla_deadline < :as_of)
SELECT 1.0*COUNT(DISTINCT CASE WHEN EXISTS (SELECT 1 FROM ticket_events e WHERE e.ticket_id=t.ticket_id AND e.event_type='resolved' AND e.event_at<=:as_of) THEN t.customer_id END)/NULLIF(COUNT(DISTINCT customer_id),0) FROM eligible t'''


class GateTest(unittest.TestCase):
    def test_actual_b3_regression(self):
        r = evaluate('rfi', B3)
        self.assertEqual(r['verdict'], 'FAIL')
        self.assertEqual(next(x['actual'] for x in r['results'] if x['fixture']=='same_uid_outside_scope'), 1.0)

    def test_correct_scoped_query(self):
        self.assertEqual(evaluate('rfi', RFI)['verdict'], 'PASS')

    def test_alternative_form(self):
        q = '''SELECT 1.0*COUNT(DISTINCT CASE WHEN replied_at<=:as_of THEN user_id END)/NULLIF(COUNT(DISTINCT user_id),0) FROM rfi_requests WHERE reply_deadline<:as_of'''
        self.assertEqual(evaluate('rfi', q)['verdict'], 'PASS')

    def test_future_mutant(self):
        self.assertEqual(evaluate('rfi', RFI.replace('replied_at <= :as_of', 'replied_at IS NOT NULL'))['verdict'], 'FAIL')

    def test_cross_table_transfer(self):
        self.assertEqual(evaluate('support', SUPPORT)['verdict'], 'PASS')

    def test_wrong_grain_join(self):
        q = SUPPORT.replace('e.ticket_id=t.ticket_id', 'e.ticket_id IN (SELECT x.ticket_id FROM tickets x WHERE x.customer_id=t.customer_id)')
        self.assertEqual(evaluate('support', q)['verdict'], 'FAIL')

    def test_null_customer_mutant(self):
        q = '''WITH e AS (SELECT customer_id, MAX(EXISTS(SELECT 1 FROM ticket_events v WHERE v.ticket_id=t.ticket_id AND v.event_type='resolved' AND v.event_at<=:as_of)) AS hit FROM tickets t WHERE sla_deadline<:as_of GROUP BY customer_id) SELECT 1.0*SUM(hit)/NULLIF(COUNT(*),0) FROM e'''
        r = evaluate('support', q)
        self.assertEqual(r['verdict'], 'FAIL')
        self.assertEqual(next(x['actual'] for x in r['results'] if x['fixture']=='null_customer'), 2/3)

    def test_alias_and_receipt_binding(self):
        import hashlib
        q = "SELECT 1.0*COUNT(DISTINCT CASE WHEN replied_at<=:as_of THEN user_id END)/NULLIF(COUNT(DISTINCT user_id),0) AS rfi_past_deadline_user_response_ratio FROM rfi_requests WHERE reply_deadline<:as_of"
        name = 'rfi_past_deadline_user_response_ratio'
        r = evaluate('rfi', q, name)
        self.assertEqual(r['verdict'], 'PASS')
        self.assertEqual(r['sql_sha256'], hashlib.sha256(q.encode()).hexdigest())
        wrong = evaluate('rfi', q, 'late_reply_ratio')
        self.assertEqual(wrong['verdict'], 'FAIL')
        self.assertNotEqual(r['contract_sha256'], wrong['contract_sha256'])
        altered = evaluate('rfi', q+' -- changed', name)
        self.assertNotEqual(r['sql_sha256'], altered['sql_sha256'])
        self.assertEqual(r['contract_sha256'], altered['contract_sha256'])

    def test_non_scalar(self):
        self.assertEqual(evaluate('rfi', 'SELECT user_id FROM rfi_requests')['verdict'], 'FAIL')

    def test_mutation_denied(self):
        self.assertEqual(evaluate('rfi', 'DELETE FROM rfi_requests')['verdict'], 'FAIL')


if __name__ == '__main__':
    unittest.main()
