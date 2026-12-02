# Dockerfile for Hugging Face Spaces (Docker SDK).
# Spaces run the container as user id 1000 and send traffic to port 7860.

FROM python:3.12-slim

# Create a normal (non-root) user, as Hugging Face recommends
RUN useradd -m -u 1000 user
USER user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH
WORKDIR /home/user/app

# Install libraries first (this layer is cached when only code changes)
COPY --chown=user requirements.txt .
RUN pip install --no-cache-dir --upgrade -r requirements.txt

# Copy the API code and the trained model
COPY --chown=user features.py rules.py main.py ./
COPY --chown=user model/ ./model/

EXPOSE 7860
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "7860"]
