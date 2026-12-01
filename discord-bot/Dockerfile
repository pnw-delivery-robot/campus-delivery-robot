FROM python:3.12-slim
WORKDIR /app
COPY discord-bot/requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY discord-bot/ /app/
COPY goals/ /goals/
ENV GOALS_YAML=/goals/research_goals.yaml GOALS_DB=/data/goals.db
VOLUME ["/data"]
CMD ["python", "bot.py"]
