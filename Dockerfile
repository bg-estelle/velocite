# Image du service VéloCité
# Construire : docker build -t velocite:$(cat VERSION) .      (ex. velocite:1.0.0)
# Le modèle doit exister AVANT la construction : lancer ./run.sh d'abord.
FROM python:3.12-slim
WORKDIR /app

# Dépendances d'abord : étape gardée en cache tant que requirements.txt ne change pas
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Puis seulement ce dont le service a besoin : le code, le modèle entraîné, la version
COPY src/ src/
COPY app/ app/
COPY models/model.pkl models/
COPY VERSION .

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
