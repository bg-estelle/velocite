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

# Bonus : le service ne tourne pas en root. Un utilisateur sans droits d'administration
# limite les dégâts si l'API était compromise (il ne peut ni installer ni modifier le système).
RUN useradd --create-home --uid 1000 velocite
USER velocite

EXPOSE 8000
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
