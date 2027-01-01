# Pre-release smoke test · 2027-01-01

A single operator ran the HTTPS checker against 30 public hosts, starting at each homepage with limit 3. The run parsed 72 HTML pages across 28 hosts. Two hosts yielded no HTML: one redirected outside the selected host, another redirected robots.txt. Some individual requests also failed. These counts describe test coverage, not users or installations.

The out-of-scope redirect initially produced a review item with no pages checked. The CLI now also marks that run incomplete. See test_offsite in test_audit.py.

In one sample the catalog and a category page shared a description. To reproduce the signal without exposing the site, put the same meta description in two HTML files in a folder and run seo-diff --audit on the folder. Check duplicate_description, then decide whether the two pages target different searches. No website was modified.
