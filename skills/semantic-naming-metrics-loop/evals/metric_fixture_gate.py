"""Execute candidate SELECTs against trusted synthetic SQLite fixtures, not production data."""
import argparse
import hashlib
import json
import math
import sqlite3
from pathlib import Path
from contextlib import closing

AS_OF = '2026-12-09 00:00:00'
BEFORE = '2026-12-08 00:00:00'
AFTER = '2026-12-10 00:00:00'
EARLY = '2026-12-07 00:00:00'

# Row contract: (record ID, subject ID, deadline, reply timestamp).
BASE = [(1, 1, BEFORE, EARLY), (2, 1, BEFORE, BEFORE),
        (3, 2, BEFORE, None), (4, 3, AFTER, EARLY)]
RFI = {
    'baseline': (BASE, .5),
    'future_event': (BASE + [(5, 2, BEFORE, AFTER)], .5),
    'same_uid_outside_scope': (BASE + [(5, 2, AFTER, EARLY)], .5),
    'deadline_boundary': (BASE + [(5, 2, AS_OF, EARLY)], .5),
    'event_boundary': (BASE + [(5, 2, BEFORE, AS_OF)], 1.0),
    'null_subject': (BASE + [(5, None, BEFORE, EARLY)], .5),
    'duplicates': (BASE + [(5, 1, BEFORE, EARLY)], .5),
    'empty_cohort': ([(1, 1, AFTER, EARLY)], None),
    'no_outcome': ([(1, 1, BEFORE, None)], 0.0),
}
# Separate event table: (ticket ID, customer ID, SLA deadline),
# and (ticket ID, event type, event time). Scope event joins by ticket, not customer.
TICKETS = [(1, 1, BEFORE), (2, 1, BEFORE), (3, 2, BEFORE), (4, 3, AFTER), (5, 2, AFTER)]
EVENTS = [(1, 'resolved', EARLY), (2, 'resolved', BEFORE), (4, 'resolved', EARLY)]
SUPPORT = {
    'baseline': (TICKETS, EVENTS, .5),
    'same_customer_outside_scope': (TICKETS, EVENTS + [(5, 'resolved', EARLY)], .5),
    'future_event': (TICKETS, EVENTS + [(3, 'resolved', AFTER)], .5),
    'wrong_event': (TICKETS, EVENTS + [(3, 'closed', EARLY)], .5),
    'event_boundary': (TICKETS, EVENTS + [(3, 'resolved', AS_OF)], 1.0),
    'duplicate_events': (TICKETS, EVENTS + [(1, 'resolved', EARLY)], .5),
    'null_customer': (TICKETS + [(6, None, BEFORE)], EVENTS + [(6, 'resolved', EARLY)], .5),
    'empty_cohort': ([(1, 1, AFTER)], [(1, 'resolved', EARLY)], None),
}


def fixtures(case):
    if case == 'rfi':
        for name, (rows, expected) in RFI.items():
            yield name, [('CREATE TABLE rfi_requests(case_id INTEGER, user_id INTEGER, reply_deadline TEXT, replied_at TEXT)',
                          'INSERT INTO rfi_requests VALUES (?,?,?,?)', rows)], expected
    elif case == 'support':
        for name, (tickets, events, expected) in SUPPORT.items():
            yield name, [('CREATE TABLE tickets(ticket_id INTEGER, customer_id INTEGER, sla_deadline TEXT)',
                          'INSERT INTO tickets VALUES (?,?,?)', tickets),
                         ('CREATE TABLE ticket_events(ticket_id INTEGER, event_type TEXT, event_at TEXT)',
                          'INSERT INTO ticket_events VALUES (?,?,?)', events)], expected
    else:
        raise ValueError('unknown fixture contract')


def evaluate(case, sql, expected_alias=None):
    """Expected values are frozen independently of candidate SQL; results are fixture-scoped."""
    if expected_alias is not None and (not isinstance(expected_alias, str) or not expected_alias.strip()):
        raise ValueError("expected_alias must be a nonempty string")
    frozen = list(fixtures(case))
    contract_sha256 = hashlib.sha256(json.dumps([AS_OF, frozen, expected_alias], ensure_ascii=False, sort_keys=True).encode("utf-8")).hexdigest()
    results = []
    for name, tables, expected in frozen:
        with closing(sqlite3.connect(':memory:')) as db:
            for ddl, insert, rows in tables:
                db.execute(ddl)
                db.executemany(insert, rows)
            db.commit()
            db.execute('PRAGMA query_only=ON')
            allowed_functions = {'count', 'sum', 'min', 'max', 'avg', 'nullif', 'coalesce', 'ifnull', 'round', 'abs', 'iif', 'total', 'julianday', 'datetime', 'date', 'strftime'}
            def authorize(action, a, b, *_):
                if action in (sqlite3.SQLITE_SELECT, sqlite3.SQLITE_READ):
                    return sqlite3.SQLITE_OK
                if action == sqlite3.SQLITE_FUNCTION and (b or '').lower() in allowed_functions:
                    return sqlite3.SQLITE_OK
                return sqlite3.SQLITE_DENY
            db.set_authorizer(authorize)
            budget = [100]
            def tick():
                budget[0] -= 1
                return int(budget[0] <= 0)
            db.set_progress_handler(tick, 1000)
            actual, error = None, None
            try:
                cursor = db.execute(sql, {'as_of': AS_OF})
                if expected_alias is not None and (not cursor.description or [col[0] for col in cursor.description] != [expected_alias]):
                    raise ValueError('result column does not match accepted alias')
                rows = cursor.fetchmany(2)
                if len(rows) != 1 or len(rows[0]) != 1:
                    raise ValueError('expected exactly one scalar result')
                actual = rows[0][0]
                ok = actual is None if expected is None else type(actual) in (int, float) and math.isclose(actual, expected, abs_tol=1e-9, rel_tol=0)
            except (sqlite3.Error, ValueError) as exc:
                ok, error = False, str(exc)
            results.append({'fixture': name, 'expected': expected, 'actual': actual, 'pass': ok, 'error': error})
    return {'case': case, 'engine': 'SQLite '+sqlite3.sqlite_version, 'as_of': AS_OF,
            'sql_sha256': hashlib.sha256(sql.encode('utf-8')).hexdigest(),
            'contract_sha256': contract_sha256, 'expected_alias': expected_alias,
            'verdict': 'PASS' if all(r['pass'] for r in results) else 'FAIL', 'results': results}


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('case', choices=('rfi', 'support'))
    parser.add_argument('sql_file', type=Path)
    parser.add_argument('--expected-alias', help='independently accepted result alias; exact match')
    args = parser.parse_args()
    receipt = evaluate(args.case, args.sql_file.read_text(encoding='utf-8'), args.expected_alias)
    print(json.dumps(receipt, ensure_ascii=False, indent=2))
    raise SystemExit(0 if receipt['verdict'] == 'PASS' else 1)
