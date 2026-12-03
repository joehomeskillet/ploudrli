"""Regression checks for conservative retirement selection, with no LDAP writes."""
import unittest
import uuid

from inventory import BASE, MARKER, selector


class SelectionTest(unittest.TestCase):
    def test_requires_exact_owned_location_and_guid_pair(self):
        guid = uuid.UUID("00112233-4455-6677-8899-aabbccddeeff")
        record = {"dn": f"CN=p-pflege,OU=People,{BASE}", "objectGUID": str(guid),
                  "guid_raw_hex": guid.bytes_le.hex()}
        location, expr = selector("p-pflege", record, False)
        self.assertEqual(location, record["dn"])
        self.assertIn("(description=" + MARKER + ")", expr)
        self.assertIn("(objectGUID=\\33\\22\\11\\00", expr)
        for patch in [{"objectGUID": str(uuid.UUID(int=0))}, {"dn": "CN=Other," + BASE},
                      {"guid_raw_hex": ""}, {"dn": "CN=p-pflege,OU=Groups," + BASE}]:
            self.assertIsNone(selector("p-pflege", {**record, **patch}, False))
        self.assertIsNone(selector("p-*)", record, False))


if __name__ == "__main__":
    unittest.main()
