# Literature radar operations

## Independent Tinbergen source

`scripts/tinbergen_source.py` reads https://tinbergen.nl/discussion-papers and
follows the official `rel=next` catalogue links. It stops after reaching an older
year, applies title keywords, and verifies dates/authors/PDF links on each official
paper page. Markup/pagination failures are errors, not successful empty harvests.
The former OpenAlex source identifier was not evidence of Tinbergen membership.
Six historical labels were corrected to unverified RePEc provenance; existing
records were retained. The other working-paper sources now paginate as well.

## Historical abstract reassessment

Run `python3 scripts/reassess_history.py --limit 5000`. Each scheduled workflow
also runs this bounded batch. Existing radar rows without abstracts come first;
then previously retrieved baseline DOIs absent from the radar are reassessed.
OpenAlex is queried in DOI batches; available abstracts are reclassified using
current topic rules. Existing followed-scholar flags/metadata are preserved.
Previously suppressed relevant papers may be added without generating historical
email. The public JSON preview keeps the existing 900-character abstract limit;
this is unrelated to full-text reading in a separate private knowledge base.

`data/abstract_reassessment.json` records each attempted DOI and outcome. Missing
upstream abstracts remain unresolved and retry after 30 days; failed HTTP batches
do not advance progress. Unattempted records take priority over repeated failures.
An executed batch is not a completed historical backfill. Check `last_run`, total
checked DOIs, enriched outcomes, unresolved outcomes, and errors. A successful
empty metadata response never means that a missing abstract has been recovered.
Crossref newly indexed abstracts are also reassessed in the normal incremental
journal update, including already-seen DOIs.

## Source health, concurrent writes, and email

`data/health.json` is written even when no candidates are found. The workflow
validates source/email errors and preserves partial progress in its final commit
step. GitHub radar runs are serialized; final pushes rebase over intervening
updates from other writers. Inspect a conflict rather than force-pushing.

Pending email is saved before SMTP. Missing credentials never clear the queue.
`data/email_delivery.json` limits normal successful delivery to one digest per
date; newly discovered items after that remain queued for the following day.
A disconnection during SMTP delivery is recorded as `delivery_unknown`; verify
whether the message arrived before manually allowing another attempt. A saved
`sending` receipt after a crash also requires review. This is not an atomic
transaction spanning SMTP and GitHub: if the final data commit cannot be pushed,
recover its receipt before rerunning. Test email does not alter normal receipts.

## Verification

`python3 -m unittest discover -s tests -v` covers official catalogue pagination,
markup/loop errors, Crossref/arXiv pagination, historical reclassification and
metadata preservation, missing credentials, daily receipt deduplication, and
ambiguous SMTP delivery. SMTP tests are mocked and do not send email. The official
Tinbergen catalogue and a real detail page were also checked over HTTPS.

Each batch also runs a bounded Crossref fallback (default `--crossref-limit 100`)
for unresolved abstracts, prioritizing existing radar rows. Its separate receipt
fields prevent an OpenAlex miss from being mistaken for a check of all sources.
Permanent HTTP 400/404/410 results are recorded rather than blocking the queue;
other failures stop that fallback pass and keep the request due. Successful
Crossref abstracts are reclassified with the same rules. Journal codes are
mapped from the configured journal names/ISSNs for newly recovered candidates.

Initial backfill checkpoint: 6,000 distinct DOIs checked via OpenAlex, with 100
of the unresolved records also checked via Crossref. This recovered abstracts
for 17 existing rows and added 39 historical abstract-only topic candidates.
The historical backfill remains in progress; missing upstream abstracts are
explicitly unresolved. Six incorrect legacy Tinbergen labels were corrected.
