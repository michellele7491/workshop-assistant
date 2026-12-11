# Chưa kiểm chứng build trên máy thật (môi trường phát triển không có Docker).
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY assistant/ assistant/
COPY app/ app/
COPY framework/ framework/
COPY packs/ packs/
COPY shared/ shared/
ENV PACK=packs/demo-ngu-ngon/pack.yaml
EXPOSE 8000
CMD ["sh", "-c", "python app/server.py --host 0.0.0.0 --port 8000 --pack $PACK --opt skip_todo=true"]
