import unittest

from app.api.internal import InwestorAPI


class RC180jFix3ConnectionAliasTests(unittest.TestCase):
    def test_conn_setter_populates_canonical_connection(self):
        api = object.__new__(InwestorAPI)
        marker = object()
        api.conn = marker
        self.assertIs(api.connection, marker)
        self.assertIs(api.conn, marker)

    def test_conn_getter_reads_canonical_connection(self):
        api = object.__new__(InwestorAPI)
        marker = object()
        api.connection = marker
        self.assertIs(api.conn, marker)


if __name__ == "__main__":
    unittest.main()
