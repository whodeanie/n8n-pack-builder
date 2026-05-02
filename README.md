# n8n-pack-builder

A Claude Agent SDK skill that turns a folder of n8n workflows into a sellable pack. Validates JSON, drafts a SETUP guide per workflow, generates a pack README, writes the listing copy, and bundles the whole thing into a zip.

## What it does

You point it at a directory of n8n workflow `.json` exports. It:

1. Validates each workflow. Refuses to bundle if any node has real credentials embedded, references localhost or private IPs, or is structurally broken.
2. Generates `SETUP.md` per workflow listing required credentials, triggers, and a 4 step quick start.
3. Writes a pack README and a `listing.json` with title, subtitle, description, tags, price.
4. Bundles everything into `output/{pack_name}.zip` ready for Gumroad upload.

## Why it exists

Selling n8n packs is mostly documentation work. The model that actually sells: every workflow ships with a SETUP guide, every credential is a placeholder, every pack reads the same so the buyer learns the layout once. Doing this by hand is the slow part. This skill makes it a one shot CLI run.

## Quick start

```bash
pip install -e .
build-n8n-pack --source ./workflows --name "Lead Routing Pack" --niche "real estate brokerages" --price 49
```

Output:

```
output/lead_routing_pack/
output/lead_routing_pack.zip
```

## Validation rules

Refuses to bundle if any of these fire:

- Workflow has no nodes.
- A credential id looks real (anything not matching `REPLACE_ME`, `TODO`, `XXX`, or `your-id-here`).
- HTTP node URL points to localhost or a private IP block.

Warns (does not block) on:

- Webhook node without an explicit path.

## How it fits the Claude Agent SDK skill pattern

`SKILL.md` declares conversational entry. The validation layer is fully deterministic Python so the LLM cannot bypass it. The model can be wired up to draft niche specific copy variations on top of the deterministic structure.

## Developing

```bash
pip install -e ".[dev]"
pytest -v
```

## License

MIT.

## Author

Kerry Dean Jr. github.com/whodeanie
