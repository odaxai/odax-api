import time
import unittest

from odax_keygen import PREFIX, check, hash_key, make_record, new_key


class KeygenTests(unittest.TestCase):
    def test_format_and_uniqueness(self):
        a, b = new_key(), new_key()
        self.assertTrue(a.startswith(PREFIX) and len(a) == 47 and a != b)

    def test_record_holds_only_the_hash(self):
        key, rec = make_record("t")
        self.assertNotIn(key, str(rec))
        self.assertEqual(rec["hash"], hash_key(key))

    def test_check(self):
        key, rec = make_record("t")
        self.assertTrue(check(key, rec))
        self.assertFalse(check(new_key(), rec))
        self.assertFalse(check("nope", rec))
        self.assertFalse(check(key, {**rec, "status": "revoked"}))
        self.assertFalse(check(key, {**rec, "expires": int(time.time()) - 1}))


if __name__ == "__main__":
    unittest.main()
