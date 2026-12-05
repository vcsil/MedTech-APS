FROM python:3.12-slim
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 MEDTECH_DB=/data/demo.sqlite3
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
RUN mkdir -p /data
EXPOSE 8000
# Variáveis: MEDTECH_API_KEY (Gemini, opcional), MEDTECH_PRO_CODE (código do profissional), MEDTECH_SECRET (opcional)
CMD ["sh","-c","uvicorn server:app --host 0.0.0.0 --port ${PORT:-8000} --proxy-headers --forwarded-allow-ips='*'"]
