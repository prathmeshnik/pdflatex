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

## Deploy on Back4App

1. Push this repo to GitHub.
2. In Back4App create a **Docker container** from the repo (it builds
   automatically from the `Dockerfile`).
3. Back4App exposes port `8080` — keep `EXPOSE 8080` / `PORT` as-is.
4. Point your client at the container's URL with the same `POST` API above.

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
