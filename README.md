# Language app

A web app for learning any language by chatting with Claude, reading the news and reviewing
flashcards. Every word in a chat reply or an article can be tapped for its meaning in that sentence
and saved as a card. Cards are scheduled with FSRS.

## Run it

Needs Node 22, Python 3.12 with [uv](https://docs.astral.sh/uv/), and Docker.

```sh
npm install                 # root: installs concurrently
npm --prefix app install    # app dependencies
cd api && uv sync && cd ..  # API dependencies
cp api/.env.example api/.env
npm run dev
```

Then open http://127.0.0.1:5173. The app runs on port 5173 and proxies `/api` to the API on
http://127.0.0.1:8000.

## More

- [`CLAUDE.md`](CLAUDE.md): commands, stack and conventions.
- `../docs/`: specs, one folder per sprint. They live next to this repo, outside it.
