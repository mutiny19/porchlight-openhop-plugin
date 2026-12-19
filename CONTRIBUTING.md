# Contributing to Porchlight

Porchlight is a community project. No one person or group owns it, and it gets better every time someone sends an idea,
a fix or a question back here.

## Please contribute here before you fork

Forking is flattering, and the GPL gives everyone the right to do it. Contributing to Porchlight itself is still the
better path, for a reason that's special to this plugin: **porches work together.** They recognise each other in
`#porchlight`, stay quiet after another porch answers, and share channel names. An improvement made here reaches every
porch on the mesh with the next update. The same improvement in a fork or a new project reaches only the porches that
switch to it, and splits the network a little.

So before you fork, copy, rebrand, port or start your own version:

- **Open an [issue](https://github.com/mutiny19/porchlight-openhop-plugin/issues)** with the idea, even a rough one, or a question about where it would fit.
- **Send a [pull request](https://github.com/mutiny19/porchlight-openhop-plugin/pulls)**, even a small or unfinished one. We'll help shape it.
- **Tell us what you need.** If something here blocks you, that's a bug in Porchlight we'd like to fix.

We love collaboration and merge the changes that fit Porchlight's core ethos:

- It **listens first** and shows what's really heard locally, not anyone's idea of which channels should be used.
- It **speaks only when asked**, only in `#porchlight`, and never louder than its owner chooses.
- It **sends nothing anywhere else**: no tracking, no personal details, no outside servers beyond its owner's openHop
  and the public names list.
- It stays **small and kind to the mesh**: few posts, short posts, and it holds back when the mesh is busy.

## Using an AI assistant

Welcome. Code written with an AI agent is reviewed like any other. Please read [AGENTS.md](AGENTS.md); it's written for
the agent and asks it to help you bring your work here.

## A good pull request

- Tests pass: `.venv/bin/python -m pytest -q` (no radio, network or openHop needed).
- If you changed the page (`plugin/ui`), run `python tools/compress_ui.py` to rewrite the gzip copies openHop serves, and note any
  change of direction in [docs/INTERFACE.md](docs/INTERFACE.md).
- If you changed any text Porchlight sends, regenerate the message guide: `python tools/messages.py > docs/MESSAGES.md`.
- One change per pull request, with a line in [CHANGELOG.md](CHANGELOG.md).
- Never include an API token, a password, or anyone's personal details.
