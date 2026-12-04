# T209 human review and integration handoff

The user and tech-pm confirmed all national numbers, including 1091, on 4 Dec 2026; this is recorded as the verification basis. Automated inspection does not imply that the user personally audited each linked page. `national.pending.json` is a candidate list, not a release seed.

- Tele-MANAS: the government press release linked in the seed lists the number and 24-hour availability.
- Emergency 112: the government directory lists this as integrated emergency response.
- Ambulance 102: the directory mentions pregnant women and children; check applicability and location before describing it broadly.
- Women 181 and 1091: check availability in the intended location; the source labels 1091 as an anti-obscene-calls cell.
- Anti-ragging, Vandrevala, AASRA and iCall: compare each number with the operator page. Confirm channel, service hours, coverage and any changes.

When moving a candidate to the release seed, include `scope: national`, the actual human confirmation basis, a real ISO `verified_on`, and the official HTTPS `source`. Include hours only if supported by the source. Never release candidates by changing only their filename.

The private campus contact file is currently empty; sourced local contacts remain to be added. It is local to the person who creates it. Review and hand over access privately; never copy it into the repo, image, logs, submission or public source manifests. Verify exclusions for every actual packaging context. The current generic guides do not replace the 22-task research or the product lead's guide when those become available.

Integration in this checkout: the Plux distress guard reads contacts, and the guide catalogue has a browser-local saved-task view. The Professor's normal, streaming, and off-the-record routes also use that no-write distress response before the ordinary turn. Plux, legacy Professor and off-the-record model text checks block common model-generated phone formats, but cannot guarantee detection of every representation. The legacy model stream buffers its reply before emitting checked sentences, so it no longer exposes an earlier fragment before a later number is rejected; this trades time to first model text for that check. Other product outputs are not covered. The T202 lighter-week offer and a product-wide response guarantee need further integration. The separate legacy Quant runtime now uses the three pinned forms in `prototype/api/seed/legacy_quant`; these are the last tracked legacy forms before the release-backed mock change. The objective keys and image build were checked against the current item banks.

Anonymity check on the local API image: the private campus file was absent, selected campus indicators had no matches, and a scan using the private local term list reported two existing economics seed files. The matches inspected were substrings inside ordinary words, consistent with the known false positive in T034. This is not an organiser scan of the full submission: non-text artifacts, the web image, final repo history, and slides/video still need the release process's checks and human visual review.
