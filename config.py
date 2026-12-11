import os
from dotenv import load_dotenv

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
load_dotenv(os.path.join(BASE_DIR, '.env'))

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "super-secret-apstin-key")
    BASE_DIR = BASE_DIR
    
    # Database (Legacy SQLite kept for local non-user caching, primary is Supabase PostgreSQL)
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'apstin.db')}")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Supabase Auth & Cloud Database Config
    SUPABASE_URL = os.environ.get("SUPABASE_URL", "")
    SUPABASE_ANON_KEY = os.environ.get("SUPABASE_ANON_KEY", "")
    SUPABASE_SERVICE_ROLE_KEY = os.environ.get("SUPABASE_SERVICE_ROLE_KEY", "")

    # Graphs
    GRAPH_DIR = os.path.join(BASE_DIR, "static", "img", "graphs")
    
    DEBUG = True
