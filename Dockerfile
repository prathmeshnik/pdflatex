# LaTeX -> PDF converter service for Back4App (HTTP container).
# POST raw .tex to /  -> 200 application/pdf.  GET / -> health check.
FROM debian:bookworm-slim

# texlive-latex-base+recommended covers article/amsmath/hyperref/graphicx;
# add texlive-latex-extra only if you need tikz etc. (bigger image).
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      texlive-latex-base \
      texlive-latex-recommended \
      texlive-fonts-recommended \
      python3 \
 && rm -rf /var/lib/apt/lists/*

# Non-root: untrusted documents compile without shell access.
RUN useradd --create-home --uid 1000 tex
USER tex
WORKDIR /app

COPY server.py /app/server.py

EXPOSE 8080
# Stateless single-process service: no graceful drain needed, and SIGTERM
# hangs on shutdown inside the container.
STOPSIGNAL SIGKILL
CMD ["python3", "/app/server.py"]
