#!/bin/bash

echo "Starting AI + Visa Digest Application..."

# Kill any existing processes on the ports
echo "Cleaning up existing processes..."
lsof -ti:8002 | xargs kill -9 2>/dev/null || echo "Port 8002 is free"
lsof -ti:3000 | xargs kill -9 2>/dev/null || echo "Port 3000 is free"

# Start backend
echo "Starting backend server on port 8002..."
cd backend
python3 main.py &
BACKEND_PID=$!
echo "Backend started with PID: $BACKEND_PID"

# Wait a moment for backend to start
sleep 2

# Start frontend
echo "Starting frontend server on port 3000..."
cd ../frontend
npm run dev &
FRONTEND_PID=$!
echo "Frontend started with PID: $FRONTEND_PID"

echo ""
echo "🚀 Application is starting up!"
echo "📱 Frontend: http://localhost:3000"
echo "🔧 Backend API: http://localhost:8002"
echo ""
echo "Press Ctrl+C to stop both servers"

# Wait for user to stop
wait