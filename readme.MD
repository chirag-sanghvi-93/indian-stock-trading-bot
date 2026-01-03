
# Angel One Trading Bot

Prerequisites:
1. Angel One Account
2. SmartAPI Account:
    - Once registered, Create App. Note down api-key and secret-key 
    - Enable TOTP: It requires username and MPIN

Tech Stack:
1. FastAPI - to implement endpoints
    - clone project
    - Setup all dependencies: pip install -r requirements.txt
2. Postgres for SQL database
    1. To setup Postgres Locally:
        - docker pull Postgres
        - docker run -d --name trading-bot-postgresdb -e POSTGRES_PASSWORD=tRadingb0t -p 5432:5432 postgres
        - docker exec -it trading-bot-postgresdb bash
        - psql -h localhost -U postgres
        - \l -> to get all databases
        - create database trading_bot;
3. To perform db migration
    - alembic revision -m "all tables" --autogenerate
    - alembic upgrade head
4. For caching, setup Redis:
    - docker run --name trading-bot-redis -p 6379:6379 -d redis redis-server --save 60 1 --loglevel warning
5. For background task, we need broker - Setup RabbitMQ:
    - docker run -d -p 5672:5672 rabbitmq


Start Python App:
- uvicorn main:app --host 0.0.0.0 --port 8080

Start Celery Worker:
- celery -A tasks purge
- celery -A tasks worker --loglevel=INFO --concurrency=1

Start Trading Bot
- python live_trading.py
