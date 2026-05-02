---
name: n8n-pack-builder
description: Generate a productized n8n workflow pack ready for sale on Gumroad. Validates JSON, drafts per workflow setup docs, generates listing copy, bundles into a zip with consistent structure. Use when the user has a set of n8n workflows and wants to package them for distribution.
allowed_tools: [Read, Write, Bash]
---

# n8n Pack Builder

Turn a folder of n8n workflow JSONs into a sellable pack: validated, documented, and bundled with consistent metadata.

## When to use

- The user has 5 to 30 n8n workflows on a theme and wants to sell them as a pack.
- The user is shipping a recurring catalog and wants identical pack structure across themes.
- The user needs setup docs that explain credentials, environment, and gotchas per workflow.

## Inputs

- `source_dir`: directory containing one or more `.json` n8n workflow exports.
- `pack_name`: short name like `Lead Routing Pack` or `Customer Support Triage Pack`.
- `niche`: target buyer like `real estate brokerages` or `ecommerce ops`.
- `price_usd`: pack listing price.

## Stages

1. Discover and parse every `.json` in `source_dir`.
2. Validate each workflow: required fields, no real credentials embedded.
3. Per workflow generate `SETUP.md`: credentials list, env vars, quick start.
4. Generate pack level `README.md` and Gumroad listing copy.
5. Bundle into `output/{pack_name}.zip` ready for upload.

## Outputs

- `output/{pack_name}/` directory with workflow JSONs, per workflow setup, README, listing copy.
- `output/{pack_name}.zip` ready for Gumroad upload.
- `output/{pack_name}/listing.json` with title, description, tags.

## Conversational entry

When the user says any of:
- "Bundle these workflows into a pack"
- "Make a Gumroad pack from this folder"
- "Productize my n8n workflows"

Run `python -m scripts.build_pack --source ./workflows --name "Lead Routing Pack" --niche "real estate" --price 49`.
