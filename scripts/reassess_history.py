#!/usr/bin/env python3
"""Bounded historical abstract reassessment. Never emails or erases existing rows."""
import argparse
import datetime as dt
import json
import time
import urllib.parse
import urllib.error
from pathlib import Path
import daily_update as radar_api

DATA = radar_api.DATA_DIR
JOURNALS = json.loads((radar_api.CFG_DIR/'journals.json').read_text())['journals']

def journal_match(source):
    for journal in JOURNALS:
        if (source.get('display_name') or '').casefold() == journal['name'].casefold() or set(source.get('issn') or []) & {journal.get('print_issn'), journal.get('electronic_issn')}:
            return journal
    return {}


def save(path, value):
    tmp = path.with_suffix(path.suffix + '.tmp')
    tmp.write_text(json.dumps(value, ensure_ascii=False, separators=(',', ':')), encoding='utf-8'); tmp.replace(path)

def apply_work(work, old=None):
    title = radar_api.plain(work.get('title') or (old or {}).get('t', ''))
    abstract = radar_api.plain(radar_api.reconstruct_abstract(work.get('abstract_inverted_index')))
    if not abstract: return None
    tags, priority, basis = radar_api.classify(title, abstract, is_scholar=bool((old or {}).get('fs')))
    if not tags and old is None: return None
    row = dict(old or {})
    location = work.get('primary_location') or {}; source = location.get('source') or {}
    doi = (work.get('doi') or '').removeprefix('https://doi.org/').lower()
    row.update(t=title, ab=abstract[:900], tp=tags, p=priority, ev=basis)
    if old is None:
        journal = journal_match(source)
        date = work.get('publication_date') or ''
        row.update(a='; '.join((a.get('author') or {}).get('display_name', '') for a in work.get('authorships', [])),
                   j=journal.get('name') or source.get('display_name', ''), jc=journal.get('code', 'OTHER'), d=date, y=date[:4], doi=doi, u='https://doi.org/'+doi,
                   oa=(work.get('open_access') or {}).get('oa_url') or '', c=work.get('cited_by_count'), kw=[],
                   sc='历史摘要重评', fs=[], rec=False, rn='', gi=False)
    row['abstract_reassessment'] = {'at': radar_api.TODAY_CST, 'source': 'OpenAlex',
                                   'previous_priority': (old or {}).get('p'), 'previous_tags': (old or {}).get('tp', [])}
    return row

def main():
    parser = argparse.ArgumentParser(); parser.add_argument('--limit', type=int, default=500); parser.add_argument('--crossref-limit', type=int, default=100); args = parser.parse_args()
    radar = json.loads((DATA/'radar.json').read_text()); baseline = json.loads((DATA/'baseline.json').read_text())
    state_path = DATA/'abstract_reassessment.json'
    state = json.loads(state_path.read_text()) if state_path.exists() else {'version': 1, 'checked': {}}
    checked = state['checked']; now = dt.datetime.now(dt.timezone.utc)
    rows = {r.get('doi', '').lower(): r for r in radar['rows'] if r.get('doi')}
    # Existing missing abstracts first; then previously suppressed baseline DOIs.
    candidates = [d for d, r in rows.items() if not r.get('ab')]
    candidates += [d.lower() for d in baseline['all_retrieved_dois'] if d.lower() not in rows]
    candidates = list(dict.fromkeys(candidates))
    def due(doi):
        rec = checked.get(doi)
        return not rec or (now - dt.datetime.fromisoformat(rec['at'])).days >= (30 if rec['status'] != 'error' else 1)
    candidates = [d for d in candidates if due(d)]
    # Unattempted work precedes retries so missing upstream abstracts cannot starve the queue.
    candidates.sort(key=lambda d: d in checked)
    queue = candidates[:max(0, args.limit)]; counts = {'attempted': 0, 'enriched': 0, 'new_candidates': 0, 'unresolved': 0, 'errors': 0}
    for offset in range(0, len(queue), 50):
        batch = queue[offset:offset+50]
        url = 'https://api.openalex.org/works?' + urllib.parse.urlencode({'filter': 'doi:'+'|'.join('https://doi.org/'+d for d in batch), 'per-page': 50, 'select': 'id,doi,title,abstract_inverted_index,authorships,primary_location,publication_date,open_access,cited_by_count'})
        try:
            works = radar_api.get_json(url, timeout=45)['results']
            found = {(w.get('doi') or '').removeprefix('https://doi.org/').lower(): w for w in works}
            for doi in batch:
                work = found.get(doi); old = rows.get(doi)
                updated = apply_work(work, old) if work else None
                status = 'missing_upstream' if not work or not work.get('abstract_inverted_index') else 'no_topic_match'
                if updated:
                    if old is not None: old.update(updated); counts['enriched'] += 1
                    else: radar['rows'].append(updated); rows[doi] = updated; counts['new_candidates'] += 1
                    status = 'enriched'
                else: counts['unresolved'] += 1
                checked[doi] = {'at': now.isoformat(), 'status': status}; counts['attempted'] += 1
        except Exception as exc:
            counts['errors'] += 1
            state['last_error'] = str(exc)[:200]
            # Do not advance failed requests or advertise a completed backfill.
            break
        time.sleep(0.3)
    # A separate bounded Crossref pass avoids treating OpenAlex absence as final.
    cr_queue = [d for d in checked if not rows.get(d, {}).get('ab') and checked[d]['status'] == 'missing_upstream' and
                (not checked[d].get('crossref_at') or (now-dt.datetime.fromisoformat(checked[d]['crossref_at'])).days >= 30)]
    cr_queue.sort(key=lambda d: d not in rows)
    counts['crossref_checked'] = 0; counts['crossref_enriched'] = 0; counts['crossref_new_candidates'] = 0; counts['crossref_errors'] = 0
    for doi in cr_queue[:max(0, args.crossref_limit)]:
        try:
            item = radar_api.get_json('https://api.crossref.org/works/'+urllib.parse.quote(doi, safe=''), timeout=30)['message']
            abstract = radar_api.plain(item.get('abstract', ''))
            if abstract:
                inv = {}
                for i, word in enumerate(abstract.split()): inv.setdefault(word, []).append(i)
                work = {'title': ' '.join(item.get('title', [])), 'abstract_inverted_index': inv,
                        'doi': 'https://doi.org/'+doi,
                        'primary_location': {'source': {'display_name': ' '.join(item.get('container-title', [])), 'issn': item.get('ISSN', [])}},
                        'publication_date': radar_api.get_date(item, 'published') or radar_api.get_date(item, 'issued'),
                        'authorships': [{'author': {'display_name': ' '.join(filter(None, [a.get('given'), a.get('family')])) or a.get('name', '')}} for a in item.get('author', [])]}
                old = rows.get(doi); updated = apply_work(work, old)
                if updated:
                    updated['abstract_reassessment']['source'] = 'Crossref'
                    if old is not None: old.update(updated); counts['crossref_enriched'] += 1
                    else: radar['rows'].append(updated); rows[doi] = updated; counts['crossref_new_candidates'] += 1
                    checked[doi]['status'] = 'enriched'
                else: checked[doi]['status'] = 'no_topic_match'
            checked[doi]['crossref_at'] = now.isoformat()
            checked[doi]['crossref_status'] = 'enriched' if abstract else 'missing_upstream'
            counts['crossref_checked'] += 1
        except urllib.error.HTTPError as exc:
            if exc.code in (400, 404, 410):
                checked[doi]['crossref_at'] = now.isoformat()
                checked[doi]['crossref_status'] = 'not_found'
                counts['crossref_checked'] += 1
                continue
            counts['crossref_errors'] += 1
            state['last_crossref_error'] = str(exc)[:200]
            break
        except Exception as exc:
            counts['crossref_errors'] += 1
            state['last_crossref_error'] = str(exc)[:200]
            # Leave this DOI due; abort this fallback pass rather than hammer an outage.
            break
        time.sleep(0.3)
    # Correct historical provenance only when it came from the old, invalid TI label.
    corrected = 0
    for row in radar['rows']:
        if row.get('jc') in ('TI', 'Tinbergen') and 'tinbergen.nl' not in (row.get('u', '') + row.get('oa', '')):
            row['j'] = 'RePEc (Tinbergen membership unverified)'; row['jc'] = 'RePEc'
            row['provenance_status'] = 'legacy_source_unverified'; corrected += 1
    radar['stats']['selected'] = len(radar['rows'])
    radar['stats']['core_count'] = sum((r.get('p') or '').startswith('A') for r in radar['rows'])
    radar['stats']['gas_count'] = sum(any(t.startswith('GAS /') or t.startswith('ISD') for t in r.get('tp', [])) for r in radar['rows'])
    state['summary'] = {'openalex_checked_total': len(checked), 'crossref_checked_total': sum('crossref_at' in r for r in checked.values()),
                        'enriched_total': sum(r['status'] == 'enriched' for r in checked.values()),
                        'unresolved_total': sum(r['status'] == 'missing_upstream' for r in checked.values()),
                        'no_topic_match_total': sum(r['status'] == 'no_topic_match' for r in checked.values())}
    state['last_run'] = {'finished_at': dt.datetime.now(dt.timezone.utc).isoformat(), 'at': now.isoformat(), **counts, 'eligible_remaining': max(0,len(candidates)-counts['attempted']), 'legacy_labels_corrected': corrected}
    save(DATA/'radar.json', radar)
    save(DATA/'radar_recent.json', {**radar, 'rows': sorted(radar['rows'], key=lambda r:r.get('d') or '', reverse=True)[:60], 'is_recent_slice': True})
    save(state_path, state)
    print(json.dumps(state['last_run'], ensure_ascii=False))
    if counts['errors'] or counts['crossref_errors']: raise SystemExit(1)

if __name__ == '__main__': main()
