from supabase import create_client, Client
from app.core.config import settings

def get_supabase_client() -> Client:
    if settings.SUPABASE_URL and settings.SUPABASE_KEY:
        return create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)
    raise Exception("Supabase credentials not found in environment variables.")

supabase = get_supabase_client()
