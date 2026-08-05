import os

class Config:
    SECRET_KEY = os.environ.get("SECRET_KEY", "super-secret-apstin-key")
    BASE_DIR = os.path.abspath(os.path.dirname(__file__))
    
    # Database
    SQLALCHEMY_DATABASE_URI = os.environ.get("DATABASE_URL", f"sqlite:///{os.path.join(BASE_DIR, 'apstin.db')}")
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    
    # Graphs
    GRAPH_DIR = os.path.join(BASE_DIR, "static", "img", "graphs")
    
    DEBUG = True
