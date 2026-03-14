FROM rasa/rasa:3.6.20-full

WORKDIR /app

# Copiar proyecto
COPY . .

# Instalar dependencias del actions server
USER root
RUN pip install --no-cache-dir openai==0.28.1

USER 1001

# Exponer puerto del servidor Rasa
EXPOSE 5005

# Comando por defecto: levantar el servidor Rasa
CMD ["run", "--enable-api", "--cors", "*", "--port", "5005"]
