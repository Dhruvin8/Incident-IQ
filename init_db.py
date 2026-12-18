import app.models  # noqa: F401 - register every model with SQLAlchemy metadata
from app.core.database import Base, engine

Base.metadata.create_all(bind=engine)

print("Database tables created successfully!")
