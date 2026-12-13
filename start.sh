#!/bin/bash
# Generate Prisma client before starting the app
prisma generate

# Start the FastAPI server
uvicorn main:app --host 0.0.0.0 --port $PORT
