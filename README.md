# shortenURL-app

A small URL shortener: you give it a long link, and it gives you a short one that leads to the same place. It is written in Python with FastAPI, and keeps its links in Redis.

> **This app is a placeholder.** It was made to give [shortenURL-gitops](https://github.com/CollinSchuster/shortenURL-gitops) something real to deliver, and that is where the real magic is: signed images, automatic promotion, gradual releases and automatic rollback. The app is small on purpose, so that the pipeline is easy to follow.

## What it does

| Request | Result |
|---|---|
| `POST /links` with `{"url": "https://..."}` | Creates a short link |
| `GET /{code}` | Sends you to the original address |
| `GET /healthz` | Is the app running? |
| `GET /readyz` | Can it do its job? Answers 503 if it cannot reach Redis |
| `GET /metrics` | Request counts and timings, which the pipeline uses to judge a release |

## Quick start

You need to know how to open a terminal and run a command. This runs the app by itself, without Kubernetes or the pipeline.

**You will need** [Docker Desktop](https://docs.docker.com/desktop/) (or Docker Engine on Linux) and [Git](https://git-scm.com/downloads). The commands with `make` are for macOS, Linux and WSL. On Windows, use the PowerShell version beside them.

### 1. Get the code and go into its folder

```bash
git clone https://github.com/CollinSchuster/shortenURL-app.git
cd shortenURL-app
```

**Run every command from here on in this main `shortenURL-app` folder.** If you open a new terminal, go back to it first. The path depends on where you cloned it, for example:

| System | Example |
|---|---|
| macOS, Linux, WSL | `cd ~/projects/shortenURL-app` |
| Windows PowerShell | `cd $HOME\projects\shortenURL-app` |

### 2. Start it

Open Docker Desktop first. Then:

| System | Command |
|---|---|
| macOS, Linux, WSL | `make up` |
| Windows PowerShell | `docker compose up --build --detach` |

This builds the app's image, then starts the app and Redis in the background. The first time takes longer, because it downloads what it needs.

### 3. Make a short link

The easiest way is in your browser. Open **http://localhost:8000/docs**, choose **POST /links**, then **Try it out**, enter an address and choose **Execute**.

Or from the terminal. macOS, Linux or WSL:

```bash
curl -X POST http://localhost:8000/links -H 'Content-Type: application/json' -d '{"url": "https://example.com"}'
```

Windows PowerShell:

```powershell
Invoke-RestMethod -Method Post -Uri http://localhost:8000/links -ContentType "application/json" -Body '{"url": "https://example.com"}'
```

The answer looks like this, with a different code:

```json
{"code":"3PaAts2F","url":"https://example.com/","short_url":"http://localhost:8000/3PaAts2F"}
```

Open the `short_url` in your browser, and you end up at the original address.

### 4. Stop it

| System | Command |
|---|---|
| macOS, Linux, WSL | `make down` |
| Windows PowerShell | `docker compose down` |

This also deletes the links you made.

**Want to see it released to three environments?** Go to the [shortenURL-gitops quick start](https://github.com/CollinSchuster/shortenURL-gitops#quick-start). It uses three terminal windows, and this repo needs only one.

## Change the code

Running the checks needs [uv](https://docs.astral.sh/uv/getting-started/installation/), which manages Python and its packages, and [Trivy](https://trivy.dev), which looks for known security holes.

| macOS, Linux, WSL | Windows PowerShell | What it does |
|---|---|---|
| `make lint` | `uv run ruff check` | Checks code style and common mistakes |
| `make test` | `uv run pytest` | Runs the tests |
| `make image` | `docker build -t shortenurl-app:dev .` | Builds the image |
| `make scan` | `trivy image --severity HIGH,CRITICAL --ignore-unfixed --exit-code 1 shortenurl-app:dev` | Fails if the image has a serious hole that has a fix. Build the image first on Windows |

### Settings

| Variable | Meaning |
|---|---|
| `REDIS_URL` | Where links are stored. Without it, they are kept in memory and lost on restart |
| `PUBLIC_BASE_URL` | The address used in short links. By default, the address you called |
| `FAULT_ERROR_RATE` | Share of user requests to fail on purpose, from 0 to 1. For testing releases |
| `FAULT_LATENCY_MS` | Delay added to each user request on purpose |

## What happens after a push

[The build](.github/workflows/ci.yaml) runs on GitHub for every change:

1. It checks the style, runs the tests, builds the image and scans it.
2. On `main`, it also publishes the image to GitHub's image storage (GHCR), named after the commit it came from. It attaches a list of everything inside (an SBOM) and signs the image, so the cluster can check who built it.

Then it stops. The build never touches the cluster. The pipeline in [shortenURL-gitops](https://github.com/CollinSchuster/shortenURL-gitops) finds the new image and takes it from there.

## Before you use it for something real

| Caution | Why |
|---|---|
| **Add sign-in and a request limit first** | Anyone who can reach the app can create links, fill its storage, or hide harmful sites behind your address |
| **Remove the `FAULT_` settings** | They exist to break the app on purpose |
| **Give Redis a backup and a password** | It has neither here, because the links are test data and only this app can reach Redis |
| **Let old links expire** | They are kept forever. When Redis is full, the pipeline's version refuses new links |

To use the pipeline with **your own app**, see [Use it for your own project](https://github.com/CollinSchuster/shortenURL-gitops#use-it-for-your-own-project).

## How to clone this repo

**Cloning** copies a repo to your computer, together with its history. To check that you have Git, run `git --version`.

**macOS (zsh) and Linux or WSL (bash)**

```bash
mkdir -p ~/projects
cd ~/projects
git clone https://github.com/CollinSchuster/shortenURL-app.git
cd shortenURL-app
ls
```

**Windows (PowerShell)**

```powershell
New-Item -ItemType Directory -Force "$HOME\projects"
cd "$HOME\projects"
git clone https://github.com/CollinSchuster/shortenURL-app.git
cd shortenURL-app
dir
```

**Windows (Command Prompt)**

```bat
mkdir "%USERPROFILE%\projects"
cd /d "%USERPROFILE%\projects"
git clone https://github.com/CollinSchuster/shortenURL-app.git
cd shortenURL-app
dir
```

Line by line: make a folder for your projects, go into it, copy the repo, go into the copy, and list what is there. To get the newest version later, run `git pull` in that folder.

If you see `destination path already exists`, you have already cloned it. If Git is not found, install it and open a new terminal.
