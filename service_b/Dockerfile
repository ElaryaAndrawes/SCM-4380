FROM python:3.12-slim

WORKDIR /app

COPY requirements.txt .

RUN pip install --no-cache-dir --timeout 180 --retries 5 -r requirements.txt

COPY service_b ./service_b

COPY availability_pb2.py .
COPY availability_pb2_grpc.py .

EXPOSE 50051

CMD ["python", "-m", "service_b.grpc_server"]