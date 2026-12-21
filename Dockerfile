FROM python:3.11-slim
WORKDIR /job
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY app app
COPY main.py ask.py ./
RUN useradd -m runner && chown -R runner /job
USER runner
ENV PYTHONUNBUFFERED=1
ENTRYPOINT ["python"]
CMD ["main.py"]
