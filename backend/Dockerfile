FROM python:3.13-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app.py model.py ./
COPY data ./data
COPY tests ./tests
EXPOSE 5000
CMD ["python", "app.py"]
