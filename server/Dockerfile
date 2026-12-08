FROM python:3.14-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install -r requirements.txt

COPY . .

RUN mkdir -p data

EXPOSE 5555

CMD ["python", "-u", "server.py"]
