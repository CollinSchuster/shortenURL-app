# shortenURL-app

URL shortener deployed by the pipeline in `../shortenURL-gitops`. The project plan, decisions and progress log are in `../shortenURL-gitops/CLAUDE.md`.

- `make lint test scan` must pass before a commit.
- Write the failing test first.
- Metrics are labelled by route pattern, never by short code.
- Keep the 0.3 s latency bucket in `metrics.py`: the SLO depends on it.
- Pin everything: Python packages in `uv.lock`, base images by digest, GitHub Actions by commit SHA.
- Conventional Commit messages. Ask before pushing.
