import asyncio
import uuid
import os
from dotenv import load_dotenv

from .dr2_parser import parse_dr2_packet
from .f1_parser import F1Parser
from db.writer import create_pool, insert_frame

load_dotenv()

PORT = 20779


class DR2Protocol(asyncio.DatagramProtocol):
    """Handles incoming DR2.0 UDP packets."""

    def __init__(self, pool, session_id):
        self.pool = pool
        self.session_id = session_id

    def datagram_received(self, data, addr):
        frame = parse_dr2_packet(data, self.session_id)
        if frame:
            # Schedule the async DB write without blocking the UDP receiver
            asyncio.ensure_future(insert_frame(self.pool, frame))


class F1Protocol(asyncio.DatagramProtocol):
    """Handles incoming F1 26 UDP packets."""

    def __init__(self, pool):
        self.pool = pool
        self.parser = F1Parser()

    def datagram_received(self, data, addr):
        frame = self.parser.update(data)
        if frame:
            asyncio.ensure_future(insert_frame(self.pool, frame))


async def run():
    dsn = os.getenv('DATABASE_URL')
    pool = await create_pool(dsn)

    loop = asyncio.get_event_loop()
    dr2_session_id = str(uuid.uuid4())

    # Comment out the inactive game listener
    await loop.create_datagram_endpoint(
        lambda: DR2Protocol(pool, dr2_session_id),
        local_addr=('127.0.0.1', PORT)
    )
    print(f"Listening for DR2.0 on port {PORT}")
    
    await loop.create_datagram_endpoint(
        lambda: F1Protocol(pool),
        local_addr=('127.0.0.1', PORT)
    )
    print(f"Listening for F1 26 on port {PORT}")
    
    
    await asyncio.sleep(86400)  # Keep running for 24 hours


if __name__ == '__main__':
    asyncio.run(run())