# PixelFix remote render server (fallback when the Halo training image cannot run Chromium).
#   docker build -f docker/render.Dockerfile -t pixelfix-render .
#   docker run --rm -p 127.0.0.1:8790:8790 pixelfix-render
# Then in the training container: export PIXELFIX_RENDER_URL=http://<host>:8790
# Use the same Playwright (Chromium) version everywhere grading happens, or layouts can shift by a pixel.
# Override with --build-arg PW=<version> to match `pip show playwright` (bench was built with 1.65.x);
# the tag must exist at mcr.microsoft.com/playwright/python.
ARG PW=1.65.0
FROM mcr.microsoft.com/playwright/python:v${PW}-noble
ARG PW
WORKDIR /opt/pixelfix
RUN pip install --no-cache-dir playwright==${PW}
COPY pixelfix ./pixelfix
ENV PYTHONPATH=/opt/pixelfix
EXPOSE 8790
CMD ["python", "-m", "pixelfix.render_server", "--host", "0.0.0.0", "--port", "8790", "--workers", "8"]
