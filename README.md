# pdflatex

Tiny LaTeX → PDF conversion service in a Docker container, sized for Back4App
(256MB RAM). POST a `.tex` file, get a PDF back.

## API

| Request | Response |
|---|---|
| `GET /` | `200 ok` (health check) |
| `POST /` (raw `.tex` body) | `200 application/pdf` |
| `POST /` (broken document) | `500` + tail of the LaTeX log |
| `POST /` (over 1MB body) | `400` |

Compiles run in a throwaway temp directory, as a non-root user, with
`-shell-escape` **off** (untrusted documents cannot run arbitrary commands).
Two `pdflatex` passes are made so `\ref`, `\cite` and `\toc` resolve.

## Run locally

```sh
podman build -t pdflatex .        # or: docker build -t pdflatex .
podman run --rm -p 8080:8080 --memory=256m pdflatex

curl -s --data-binary @main.tex -o out.pdf http://localhost:8080/
```

## Deploy on Google Cloud Run

`.github/workflows/deploy.yml` builds the image and redeploys the Cloud Run
service whenever you push a version tag.

One-time setup:

1. In GCP, create a service account and grant it **Cloud Run Admin** and
   **Service Account User**, plus **Artifact Registry Writer** on the project.
2. Create a JSON key for it and add it to the GitHub repo as the secret
   `GCP_SA_KEY` (Settings → Secrets and variables → Actions).

Then deploy a new version with:

```sh
git tag v1.0.0 && git push origin v1.0.0
```

The workflow pushes `asia-south1-docker.pkg.dev/madebynik-portfolio/pdflatex/pdflatex:<tag>`
and deploys it to the `pdflatex` Cloud Run service in `asia-south1` (256Mi,
port 8080, public). Point your client at the service URL with the same
`POST` API above.

## Notes & limits

- Base TeX Live set: `texlive-latex-base`, `texlive-latex-recommended`,
  `texlive-fonts-recommended`. If a document fails with
  `LaTeX Error: File 'xyz.sty' not found`, add the matching package to the
  Dockerfile (e.g. `texlive-latex-extra` for tikz, `texlive-science` for
  algorithms) — the image gets bigger.
- Requests are served **one at a time** on purpose: two parallel `pdflatex`
  runs would exceed 256MB.
- Each compile is killed after 120s (`504`).
- Large documents (big figures, long beamer decks) may still OOM at 256MB.
