FROM python:3.12-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY phone_bot ./phone_bot
# History lives in /data; mount a volume there. Secrets come from --env-file.
ENV DB_PATH=/data/history.db
VOLUME /data
CMD ["python", "-m", "phone_bot"]
