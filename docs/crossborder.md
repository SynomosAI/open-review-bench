# What leaves the machine, and where it goes

`GLOBAL.md` row 10 of the privacy table read: *not yet — nothing leaves the machine, so there is no flow to configure*. The first half was a belief and the second half was false. This repository pushes its own bytes to a host in another country on every round. It reads its own publication back, installs a package from a package index, fetches an archive from a sibling repository, asks public pages what they say, and posts a comment when an issue arrives. None of that was written down where a reader could count it.

A register that lists nothing cannot be told apart from a register nobody kept. `crossborder/flows.json` lists every flow, and `crossborder/crossborder.py` checks it against the tree rather than against a memory of the tree.

```
python crossborder/crossborder.py --status
8 flow(s) over 12 site(s); 6 cross a border, 1 go to a country nobody here can name,
0 stay domestic, 1 never leave the machine; 2 of them write, and each says where the write is logged
```

## How the rows were found

Not by reciting a policy. `--scan` walks the tree and reports every file that can reach the network — a Python file that imports `urllib`, `http.client`, `socket`, `requests` and the like, or a workflow that runs `git push`, `git clone`, `curl`, `wget`, `pip install`, or inlines `urllib`. On this commit that is eleven sites: six Python files and five workflows.

`--check` then refuses any detected site that no row claims. A new network call cannot arrive quietly: it arrives with a red check, and the fix is either to declare it or to delete it.

## What a row carries

The eighth row is this round's: `cite/cite.py` asks the DigiCert Timestamp Authority for a token over the report digest, which is the one outbound call in the tree that carries a hash and nothing else. It was added the same day the checker started refusing it, which is the mechanism working rather than a formality.

Each row has `id`, `what`, `direction` (`read` or `write`), `sites`, `destinations` (host, country, and the party when it is a company), `data`, `purpose`, `basis`, `frequency`, `log`, `retention_at_recipient`, and `border`.

`border` is not typed by hand. The register states `from_country`, and the checker recomputes each row from its destinations: `domestic`, `cross`, `unknown`, or `loopback`. A row whose typed border disagrees with the computed one is refused, because that is a row nobody computed.

## What the checker refuses

- A file that can reach the network and is claimed by no row. That is an undeclared flow, whatever the file does with the answer.
- A row with no `sites`. A sentence about nothing.
- A site named twice, under two rows. One pipe has one owner.
- A site that is not in the tree any more, so the register describes a file that no longer exists.
- A destination with no `host`, or with no `country`.
- A destination whose country is `unknown` with no `note`. Not knowing is a record; not knowing and not saying why is a shrug.
- A row whose `basis` says *comply*, *conform*, *certify*, *satisfy* or *meet*. Those are conclusions, and a register of facts does not hold conclusions. The same five words are banned in `compliance/`, for the same reason.
- A row declared `read` whose site can push, post or otherwise write. The register contradicting the code beside it.
- A row declared `write` with an empty `log`. A write that nobody can find afterwards is not accounted for.
- Any row missing a direction, or a register with no `from_country`.

`--selftest` is 15/15: one case per refusal, plus two that must pass — an `unknown` country with a written reason, and the register as it stands in the tree.

## The seven rows, in one breath

Publishing the tree (`write`, to `github.com`, US). Answering an issue with the bench's verdict (`write`, to `api.github.com`, US). Reading the publication back to compare bytes (`read`, `api.github.com` and `codeload.github.com`, US). Fetching the exact bytes of a cited clause (`read`, `raw.githubusercontent.com`, US). Asking public pages of other projects what they say (`read`, a host named at run time in `competitors/`, country **unknown** and said so). Probing a loopback address, which never leaves the machine (`loopback`). Downloading what CI needs to run the battery (`read`, `pypi.org` and `github.com`, US).

Five rows cross a border, one crosses into a country nobody here can name, one stays inside the machine.

## What this cannot do

It cannot stop a flow. It cannot see a request made by a tool this tree does not contain — a browser, an editor, a package manager run by hand. It cannot know what the receiving party does with its own logs; the row says what the tree sends, not what the far end keeps. It cannot tell whether a stated country is the country the bytes actually traversed.

What it can do is make the question countable: **twelve sites, eight rows, zero undeclared**, and a checker that turns a new one red before it ships.

## Reproducing it

```
python crossborder/crossborder.py --scan
python crossborder/crossborder.py --status
python crossborder/crossborder.py --check
python crossborder/crossborder.py --selftest
```

Chinese page: [crossborder.zh-CN.md](crossborder.zh-CN.md).