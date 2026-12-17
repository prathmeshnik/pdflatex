# LaTeX -> PDF converter service for Back4App (HTTP container).
# POST raw .tex to /  -> 200 application/pdf.  GET / -> health check.
FROM debian:bookworm-slim

# Smallest set that still compiles ordinary documents:
#  - latex-base+recommended: article, amsmath, hyperref, graphicx
#  - fonts-recommended: times/helvetica (psnfss) and lmodern
#  - latex-extra: titlesec/enumitem/parskip/microtype (resume.tex needs them)
#  - python3: full stdlib needed for http.server (python3-minimal lacks it)
# Perl + ICU stay: hard dependencies of texlive-binaries, not removable.
# Add texlive-science/tikz docs only if a doc needs them (adds more).
RUN apt-get update \
 && apt-get install -y --no-install-recommends \
      texlive-latex-base \
      texlive-latex-recommended \
      texlive-latex-extra \
      texlive-fonts-recommended \
      python3 \
 && rm -rf /var/lib/apt/lists/* /usr/share/doc /usr/share/man /usr/share/locale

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
