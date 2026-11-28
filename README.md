# Political Avatar

A web app that builds your "political avatar": a profile of your political
values that can say which parties you're closest to and how you would vote on
bills. Inspired by César Hidalgo's idea of
[Augmented Democracy](https://augmenteddemocracy.com/) (digital twins that help
citizens take part in more decisions).

## What it does

- **Quiz** — rate statements (quick, adaptive or extended) or start from an
  ideology. Your answers set 21 sliders, grouped into 5 broad axes: Economic,
  Civil, Societal, Diplomatic and Development.
- **Results** — your position on a compass with the parties in parliament,
  your values, and how closely you match each party and ideology.
- **Positions** — your avatar's choice on 50+ policy topics (e.g. Health
  System, Migration, Working Hours), each with options from one end to the
  other. You can rate any option yourself to override the avatar.
- **Bill Inbox** — your avatar votes on real and example bills, compared with
  the law in force. Your own votes teach it.
- **Countries** — Portugal, Spain, France, Germany, Italy, Czechia, Brazil,
  Peru and the United States, each with its current laws and parties.
- **Languages** — English, Portuguese (Portugal) and Spanish (Peru).

## Running it

Requirements: Python 3.10+ and Node.js 18+.

```sh
# Build the web interface (once, and after changing anything in web/)
cd web
npm install
npm run build
cd ..

# Start the app (opens http://127.0.0.1:8765 in your browser)
python3 server.py
```

Options: `--port 8765`, `--host 127.0.0.1`, `--no-browser`.

To work on the interface with live reload, run `python3 server.py` and, in
another terminal, `cd web && npm run dev`.

To share the app with friends over Tailscale, see
[deploy/README.md](deploy/README.md).

## Project layout

| Path | What it holds |
|---|---|
| `server.py` | Web server and JSON API (Python standard library only) |
| `avatar.py` | The profile: scoring, stances on each topic, party matching, bill votes, learning from votes |
| `axes.py` | The 5 axes and 21 sliders |
| `laws.py` | The policy topics and their options |
| `questions*.py`, `scoring.py`, `adaptive.py` | Quiz statements and how answers become slider scores |
| `ideologies.py` | Ideologies used as starting points and for comparison |
| `bills.py`, `budget.py` | Example and real bills, and their budget impact |
| `baselines/` | One file per country: laws in force and parties |
| `locales/` | Translations of the content (topics, bills, parties) |
| `web/` | The interface (React + TypeScript + Vite); its own translations are in `web/src/locales/` |
| `scripts/` | Data import tools (e.g. CHES expert survey) |
| `tests/` | Test suite (`python3 -m pytest`) |

## Data

Party positions for the European countries come from the
[Chapel Hill Expert Survey](https://www.chesdata.eu/) (2024). Brazil, Peru and
the United States are estimated by hand from programmes and voting records.
Current laws are a best-effort mapping onto the app's topics and should be
checked before relying on them.
