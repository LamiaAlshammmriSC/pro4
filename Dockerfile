# 1) 
FROM python:3.12-slim

# 2) 
ENV PYTHONUNBUFFERED=1 FLASK_DEBUG=0

# 3) 
WORKDIR /app

# 4) 
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt

# 5) 
COPY backend ./backend
COPY frontend ./frontend

# 6) 
WORKDIR /app/backend

# 7) 
EXPOSE 5050

# 8)
CMD ["gunicorn", "--workers", "1", "--threads", "4", "--bind", "0.0.0.0:5050", "app:app"]
