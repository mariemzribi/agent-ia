FROM python:3.12-slim
 
RUN apt-get update && apt-get install -y tesseract-ocr tesseract-ocr-fra
 
WORKDIR /app
 
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
 
COPY app.py modele_clients.pkl clients.csv credits.csv ./
 
EXPOSE 8000
 
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000"]