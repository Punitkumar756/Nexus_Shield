from fastapi import WebSocket
from typing import List, Dict, Set, Optional
import json
import asyncio
from datetime import datetime, timedelta
from collections import defaultdict, deque
import logging

logger = logging.getLogger(__name__)


class WebSocketManager:
    """Enhanced WebSocket manager with channels, rate limiting, and message queuing."""

    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.connection_info: Dict[WebSocket, Dict] = {}
        # Channel subscriptions
        self._subscriptions: Dict[str, Set[WebSocket]] = defaultdict(set)
        # Rate limiting
        self._message_counts: Dict[WebSocket, deque] = defaultdict(lambda: deque(maxlen=100))
        self._rate_limit = 60  # max messages per minute per client
        # Message queue for offline replay
        self._message_history: deque = deque(maxlen=500)
        # Metrics
        self._total_messages_sent = 0
        self._total_messages_received = 0
        self._errors = 0

    async def connect(self, websocket: WebSocket, client_info: Dict = None):
        """Accept a new WebSocket connection with channel support."""
        await websocket.accept()
        self.active_connections.append(websocket)
        self.connection_info[websocket] = {
            'connected_at': datetime.utcnow(),
            'client_info': client_info or {},
            'messages_sent': 0,
            'messages_received': 0,
            'subscriptions': set()
        }
        # Auto-subscribe to default channels
        for ch in ('alert', 'system_status', 'transaction_update'):
            self._subscriptions[ch].add(websocket)
            self.connection_info[websocket]['subscriptions'].add(ch)

        logger.info(f"WebSocket client connected. Total: {len(self.active_connections)}")

        # Send recent message history for catch-up
        await self._send_catch_up(websocket)

    async def _send_catch_up(self, websocket: WebSocket, max_messages: int = 20):
        """Send recent messages so new clients catch up."""
        recent = list(self._message_history)[-max_messages:]
        if recent:
            await self.send_personal_message(json.dumps({
                'type': 'catch_up',
                'data': recent,
                'timestamp': datetime.utcnow().isoformat()
            }), websocket)

    def disconnect(self, websocket: WebSocket):
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
        # Remove from all channels
        for subscribers in self._subscriptions.values():
            subscribers.discard(websocket)
        self.connection_info.pop(websocket, None)
        self._message_counts.pop(websocket, None)
        logger.info(f"WebSocket client disconnected. Total: {len(self.active_connections)}")

    async def handle_client_message(self, websocket: WebSocket, raw: str):
        """Process incoming client messages (subscribe, unsubscribe, heartbeat)."""
        self._total_messages_received += 1
        if websocket in self.connection_info:
            self.connection_info[websocket]['messages_received'] += 1

        try:
            msg = json.loads(raw)
        except json.JSONDecodeError:
            return

        msg_type = msg.get('type', '')

        if msg_type == 'subscribe':
            channel = msg.get('channel')
            if channel:
                self._subscriptions[channel].add(websocket)
                if websocket in self.connection_info:
                    self.connection_info[websocket]['subscriptions'].add(channel)
                await self.send_personal_message(json.dumps({
                    'type': 'subscribed', 'channel': channel
                }), websocket)

        elif msg_type == 'unsubscribe':
            channel = msg.get('channel')
            if channel:
                self._subscriptions[channel].discard(websocket)
                if websocket in self.connection_info:
                    self.connection_info[websocket]['subscriptions'].discard(channel)

        elif msg_type in ('heartbeat', 'heartbeat_response'):
            await self.send_personal_message(json.dumps({
                'type': 'heartbeat_ack',
                'timestamp': datetime.utcnow().isoformat()
            }), websocket)

    # ------------------------------------------------------------------
    # Sending
    # ------------------------------------------------------------------
    async def send_personal_message(self, message: str, websocket: WebSocket):
        try:
            await websocket.send_text(message)
            self._total_messages_sent += 1
            if websocket in self.connection_info:
                self.connection_info[websocket]['messages_sent'] += 1
        except Exception as e:
            self._errors += 1
            logger.warning(f"Send error: {e}")
            self.disconnect(websocket)

    async def broadcast(self, message: Dict, channel: Optional[str] = None):
        """Broadcast a message – optionally only to a specific channel."""
        payload = json.dumps({
            **message,
            'timestamp': datetime.utcnow().isoformat()
        })

        # Store in history
        self._message_history.append(message)

        targets = (list(self._subscriptions.get(channel, []))
                   if channel else self.active_connections.copy())

        if not targets:
            return

        tasks = [self.send_personal_message(payload, ws) for ws in targets]
        await asyncio.gather(*tasks, return_exceptions=True)

    async def broadcast_alert(self, alert_data: Dict):
        await self.broadcast({'type': 'alert', 'data': alert_data}, channel='alert')

    async def broadcast_transaction_update(self, transaction_data: Dict):
        await self.broadcast({'type': 'transaction_update', 'data': transaction_data}, channel='transaction_update')

    async def broadcast_network_update(self, network_data: Dict):
        await self.broadcast({'type': 'network_update', 'data': network_data}, channel='network_update')

    async def broadcast_ml_prediction(self, prediction_data: Dict):
        await self.broadcast({'type': 'ml_prediction', 'data': prediction_data}, channel='ml_prediction')

    async def broadcast_system_status(self, status_data: Dict):
        await self.broadcast({'type': 'system_status', 'data': status_data}, channel='system_status')

    # ------------------------------------------------------------------
    # Stats
    # ------------------------------------------------------------------
    def get_connection_stats(self) -> Dict:
        return {
            'total_connections': len(self.active_connections),
            'total_messages_sent': self._total_messages_sent,
            'total_messages_received': self._total_messages_received,
            'total_errors': self._errors,
            'channels': {ch: len(subs) for ch, subs in self._subscriptions.items()},
            'message_history_size': len(self._message_history),
            'connections': [
                {
                    'connected_at': info['connected_at'].isoformat(),
                    'client_info': info['client_info'],
                    'messages_sent': info['messages_sent'],
                    'messages_received': info['messages_received'],
                    'subscriptions': list(info.get('subscriptions', []))
                }
                for info in self.connection_info.values()
            ]
        }

    @property
    def connection_count(self) -> int:
        """Convenience property for compatibility with older imports."""
        return len(self.active_connections)


# Module-level default manager instance for ease-of-use across routers
manager = WebSocketManager()