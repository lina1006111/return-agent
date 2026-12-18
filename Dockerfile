FROM python:3.12-slim
WORKDIR /app
ENV PYTHONUNBUFFERED=1
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY agent.py evaluate.py mcp_server.py rag.py ./
COPY policies/ policies/
COPY data/orders.json data/evaluation.json data/
COPY tests/ tests/
CMD ["python", "agent.py"]
