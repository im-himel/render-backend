import asyncio, sys, types, unittest

try:
    from pymongo.errors import DuplicateKeyError
except ImportError:
    DuplicateKeyError = type("DuplicateKeyError", (Exception,), {})
    sys.modules["pymongo"] = types.ModuleType("pymongo")
    sys.modules["pymongo.errors"] = types.SimpleNamespace(DuplicateKeyError=DuplicateKeyError)

import leader


def match(doc, query):
    for key, want in query.items():
        if key == "$or":
            if not any(match(doc, q) for q in want):
                return False
        elif isinstance(want, dict):
            if key not in doc or ("$lt" in want and not doc[key] < want["$lt"]) or ("$gt" in want and not doc[key] > want["$gt"]):
                return False
        elif doc.get(key) != want:
            return False
    return True


class Fake:
    def __init__(self):
        self.docs = {}

    async def find_one(self, query):
        return next((d for d in self.docs.values() if match(d, query)), None)

    async def update_one(self, query, update, upsert=False):
        doc = await self.find_one(query)
        if doc is None:
            if not upsert:
                return
            if query["_id"] in self.docs:
                raise DuplicateKeyError("held")
            doc = self.docs[query["_id"]] = {"_id": query["_id"]}
        doc.update(update["$set"])


class LeaderTests(unittest.TestCase):
    def test_failover_and_return(self):
        async def run():
            col = Fake()
            tick = lambda me, t: leader.tick(col, me, t)
            self.assertTrue(await tick("primary", 1000))
            self.assertFalse(await tick("backup-1", 1001))
            self.assertFalse(await tick("backup-2", 1002))
            # primary dies: backup-1 takes over, backup-2 stays out
            self.assertTrue(await tick("backup-1", 1040))
            self.assertFalse(await tick("backup-2", 1041))
            # primary returns: waits until backup-1 releases, then takes over
            self.assertFalse(await tick("primary", 1045))
            self.assertFalse(await tick("backup-1", 1046))
            self.assertTrue(await tick("primary", 1047))
        asyncio.run(run())
