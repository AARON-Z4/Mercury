import os
from supabase import create_client, Client
from datetime import datetime
from dotenv import load_dotenv

# Load environment variables from .env file up one level (in the project root) or locally
load_dotenv(os.path.join(os.path.dirname(__file__), '../../.env'))
load_dotenv()

class SupabaseManager:
    """
    Handles logging session and zone events to Supabase from the Vision Engine.
    Requires SUPABASE_URL and SUPABASE_KEY environment variables.
    """
    def __init__(self, tenant_id: str):
        url: str = os.getenv("SUPABASE_URL", "mock_url")
        key: str = os.getenv("SUPABASE_KEY", "mock_key")
        
        self.tenant_id = tenant_id
        
        try:
            self.supabase: Client = create_client(url, key)
            self.active = True
            print("Supabase connected.")
        except Exception as e:
            print(f"Warning: Could not initialize Supabase connection. Proceeding in mock mode. Error: {e}")
            self.active = False
            self.supabase = None

    def create_session(self, global_track_id: str, camera_id: str = "camera-1") -> str:
        """
        Create a new session record in DB.
        """
        if not self.active:
            return "mock_session_uuid"
            
        try:
            res = self.supabase.table('sessions').insert({
                "tenant_id": self.tenant_id,
                "camera_id": camera_id,
                "global_track_id": global_track_id,
                "first_seen_at": datetime.utcnow().isoformat()
            }).execute()
            
            if res.data:
                return res.data[0]['id']
        except Exception as e:
            print(f"Failed to create session: {e}")
            
        return None

    def log_zone_event(self, session_id: str, zone_id: str, entered_at: str, exited_at: str = None):
        """
        Log an entry or exit event for a specific zone.
        """
        if not self.active:
            print(f"[Mock DB] Zone Event - Session {session_id} Zone {zone_id} | Enter: {entered_at} | Exit: {exited_at}")
            return
            
        try:
            data = {
                "tenant_id": self.tenant_id,
                "session_id": session_id,
                "zone_id": zone_id,
                "entered_at": entered_at
            }
            if exited_at:
                data["exited_at"] = exited_at
                
            res = self.supabase.table('zone_events').insert(data).execute()
            return res.data
        except Exception as e:
            print(f"Failed to log zone event: {e}")
