FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir --timeout 180 --retries 5 -r requirements.txt
COPY service_a ./service_a

COPY availability_pb2.py .
COPY availability_pb2_grpc.py .
COPY availability.wsdl .

EXPOSE 8000

CMD ["uvicorn", "service_a.main:app", "--host", "0.0.0.0", "--port", "8000"]