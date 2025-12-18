
import asyncio
import random
import json
from datetime import datetime
from typing import List, Dict

class GuardianService:
    """
    Autonomous Security Agent.
    Monitors data streams and identifies threats.
    """
    
    def __init__(self):
        self.active_connections = []
        self.is_running = False
        self.risk_level = "LOW"
        
    async def connect(self, websocket):
        await websocket.accept()
        self.active_connections.append(websocket)
        
    def disconnect(self, websocket):
        self.active_connections.remove(websocket)
        
    async def broadcast(self, message: dict):
        for connection in self.active_connections:
            try:
                await connection.send_text(json.dumps(message))
            except Exception:
                pass # Connection likely closed

    async def start_monitoring(self):
        """Main autonomous loop."""
        self.is_running = True
        print("🛡️ Guardian Agent Activated")
        
        while self.is_running:
            # 1. Simulate Scanning
            await self.broadcast({
                "type": "SCAN",
                "content": "Scanning global data streams...",
                "timestamp": datetime.now().isoformat()
            })
            await asyncio.sleep(2)
            
            # 2. Simulate Local Analysis
            feeds = [
                "Analzying local police radio frequencies...",
                "Parsing social media sentiment (Twitter/X)...",
                "Checking seismic activity logs...",
                "Verifying flight path status...",
                "Monitoring traffic camera feeds..."
            ]
            
            feed = random.choice(feeds)
            await self.broadcast({
                "type": "LOG",
                "content": feed,
                "timestamp": datetime.now().isoformat()
            })
            await asyncio.sleep(3)
            
            # 3. Random Threat Detection (Simulated for Demo)
            if random.random() < 0.2: # 20% chance of threat
                threat = self._generate_threat()
                await self.broadcast({
                    "type": "ALERT",
                    "content": threat,
                    "timestamp": datetime.now().isoformat()
                })
                # Simulate reasoning pause
                await asyncio.sleep(1)
                await self.broadcast({
                    "type": "REASONING",
                    "content": f"Threat detected. Proximity: {random.randint(500, 5000)}m. Wind direction: NW. Risk assessed as {threat['severity']}.",
                    "timestamp": datetime.now().isoformat()
                })
                
            await asyncio.sleep(3)

    def _generate_threat(self) -> dict:
        scenarios = [
            {"title": "Civil Unrest Detected", "body": "Large gathering identified at City Center breakdown.", "severity": "HIGH"},
            {"title": "Severe Weather Inbound", "body": "Flash flood warning issued for current sector.", "severity": "MEDIUM"},
            {"title": "Suspicious Activity", "body": "Pattern match: Organized picket line forming near hotel.", "severity": "LOW"},
            {"title": "Transport Disruption", "body": "Metro line B suspended due to security incident.", "severity": "MEDIUM"}
        ]
        return random.choice(scenarios)

guardian_service = GuardianService()
