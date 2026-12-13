FROM python:3.11-slim

WORKDIR /app

# 무거운 패키지 설치 시 캐시 활용을 위해 분리
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]