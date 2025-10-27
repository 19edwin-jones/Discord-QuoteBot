FROM python:3.13.2-slim

ENV PYTHONDONTWRITEBYTECODE=1
ENV PYTHONUNBUFFERED=1

WORKDIR /app

# Install Python deps first for better layer caching
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy only the code you need
COPY main.py BotCommands.py GenerateImage.py ./

# Run as non-root
RUN useradd -m appuser
USER appuser

# Default process: python main.py
ENTRYPOINT ["python"]
CMD ["main.py"]
