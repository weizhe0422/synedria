FROM python:3.12-slim
WORKDIR /opt/kairos
ENV PYTHONDONTWRITEBYTECODE=1 PYTHONUNBUFFERED=1 KAIROS_CONTAINER=1 SYNEDRIA_HOME=/data KAIROS_HOME=/data
RUN mkdir -p /data && chown 10001:10001 /data
COPY synedria kairos LICENSE NOTICE ./
COPY app/ app/
RUN chmod 755 synedria kairos
USER 10001:10001
EXPOSE 8891
ENTRYPOINT ["./synedria"]
CMD ["demo"]
