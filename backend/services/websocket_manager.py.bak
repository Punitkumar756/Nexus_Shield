from fastapi import WebSocket
from typing import List, Dict
import json
import asyncio
from datetime import datetime

class WebSocketManager:
    """Manages WebSocket connections for real-time updates"""
    
    def __init__(self):
        self.active_connections: List[WebSocket] = []
        self.connection_info: Dict[WebSocket, Dict] = {}
    
    async def connect(self, websocket: WebSocket, client_info: Dict = None):
        """Accept a new WebSocket connection"""
        await websocket.accept()
        self.active_connections.append(websocket)
        self.connection_info[websocket] = {
            'connected_at': datetime.utcnow(),
            'client_info': client_info or {}
        }
        print(f"WebSocket client connected. Total connections: {len(self.active_connections)}")
    
    def disconnect(self, websocket: WebSocket):
        """Remove a WebSocket connection"""
        if websocket in self.active_connections:
            self.active_connections.remove(websocket)
            if websocket in self.connection_info:
                del self.connection_info[websocket]
        print(f"WebSocket client disconnected. Total connections: {len(self.active_connections)}")
    
    async def send_personal_message(self, message: str, websocket: WebSocket):
        """Send a message to a specific WebSocket connection"""
        try:
            await websocket.send_text(message)
        except Exception as e:
            print(f"Error sending personal message: {e}")
            self.disconnect(websocket)
    
    async def broadcast(self, message: Dict):
        """Broadcast a message to all connected clients"""
        if not self.active_connections:
            return
        
        message_text = json.dumps({
            **message,
            'timestamp': datetime.utcnow().isoformat()
        })
        
        # Create tasks for all connections
        tasks = []
        for connection in self.active_connections.copy():  # Copy to avoid modification during iteration
            tasks.append(self.send_personal_message(message_text, connection))
        
        # Send to all connections concurrently
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
    
    async def broadcast_alert(self, alert_data: Dict):
        """Broadcast a new alert to all clients"""
        await self.broadcast({
            'type': 'alert',
            'data': alert_data
        })
    
    async def broadcast_transaction_update(self, transaction_data: Dict):
        """Broadcast transaction updates to all clients"""
        await self.broadcast({
            'type': 'transaction_update',
            'data': transaction_data
        })
    
    async def broadcast_network_update(self, network_data: Dict):
        """Broadcast network analysis updates to all clients"""
        await self.broadcast({
            'type': 'network_update',
            'data': network_data
        })
    
    async def broadcast_ml_prediction(self, prediction_data: Dict):
        """Broadcast ML prediction results to all clients"""
        await self.broadcast({
            'type': 'ml_prediction',
            'data': prediction_data
        })
    
    async def broadcast_system_status(self, status_data: Dict):
        """Broadcast system status updates to all clients"""
        await self.broadcast({
            'type': 'system_status',
            'data': status_data
        })
    
    def get_connection_stats(self) -> Dict:
        """Get statistics about current connections"""
        return {
            'total_connections': len(self.active_connections),
            'connections': [
                {
                    'connected_at': info['connected_at'].isoformat(),
                    'client_info': info['client_info']
                }
                for info in self.connection_info.values()
            ]
        }