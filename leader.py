# Keeps exactly one command server active: primary if alive, otherwise any available backup.
# State lives in the shared MongoDB.
import asyncio
import logging
import time

from pymongo.errors import DuplicateKeyError

TTL = 30       # seconds a lease or heartbeat stays valid
INTERVAL = 8   # seconds between renewals
LEASE = "command_lease"


def priority(instance_id):
    # primary first; every backup is equal, so whichever is available takes over
    return 0 if instance_id == "primary" else 1


async def tick(col, me, now=None):
    """Heartbeat, then take or renew the lease. True means this node should be active."""
    now = time.time() if now is None else now
    rank = priority(me)
    await col.update_one({"_id": f"node:{me}"}, {"$set": {"rank": rank, "seen": now}}, upsert=True)
    if await col.find_one({"rank": {"$lt": rank}, "seen": {"$gt": now - TTL}}):
        # A preferred node is alive: give up the lease if we hold it.
        await col.update_one({"_id": LEASE, "owner": me}, {"$set": {"expires": 0}})
        return False
    try:
        await col.update_one(
            {"_id": LEASE, "$or": [{"owner": me}, {"expires": {"$lt": now}}]},
            {"$set": {"owner": me, "expires": now + TTL}},
            upsert=True,
        )
    except DuplicateKeyError:  # someone else holds it
        return False
    return True


async def wait_for_leadership(col, me):
    while True:
        try:
            if await asyncio.wait_for(tick(col, me), 5):
                return
        except Exception as error:
            logging.warning("Leader check failed: %s", type(error).__name__)
        await asyncio.sleep(INTERVAL)


async def hold_leadership(col, me, on_lost):
    renewed = time.monotonic()
    while True:
        await asyncio.sleep(INTERVAL)
        try:
            if not await asyncio.wait_for(tick(col, me), 5):
                return on_lost()
            renewed = time.monotonic()
        except Exception as error:
            logging.warning("Lease renewal failed: %s", type(error).__name__)
            # Stop before the lease expires, so two nodes never answer at once.
            if time.monotonic() - renewed > TTL - 14:
                return on_lost()
