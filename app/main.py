from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.database import engine, Base
from app.routes.chat import router

# Create database tables
Base.metadata.create_all(bind=engine)

app = FastAPI(
    title="HCP CRM - AI Assistant",
    description="AI-First CRM for logging and managing HCP interactions",
    version="1.0.0",
)

# CORS configuration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routes
app.include_router(router)


@app.get("/")
async def root():
    return {"message": "HCP CRM API is running", "version": "1.0.0"}


@app.get("/health")
async def health():
    return {"status": "healthy"}
