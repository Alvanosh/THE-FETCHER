# Organizer Walkthrough — THE FETCHER

## Intended exploit chain
1. The preview API accepts only submitted HTTP URLs whose hostname ends in `.test`, and rejects a few literal blocked hostnames.
2. Submit `http://preview-source.test:9001/go`. The simulated resolver maps this hostname to the local partner service.
3. The partner responds with a redirect to `http://admin.internal:9002/secure?...`.
4. The preview handler follows the redirect without re-running its destination policy. `admin.internal` is mapped to loopback by the challenge's private host map.
5. The redirect URL includes a percent-encoded CRLF sequence in the `tag` query parameter.
6. The fetch helper decodes the query value and copies it into a raw `X-Preview-Tag` header without rejecting CR/LF. This forges a second header: `X-Internal-Role: admin`.
7. The internal admin service sees the forged header and returns the flag.

## Flag
`OXCODE{REDIRECT_TRUST_GAP_FORGED_HEADER_ACCESS}`

## Reference command
```bash
python3 app/server.py
# In another terminal:
python3 solve.py http://127.0.0.1:5000
```

## Safety boundary
The challenge simulates DNS with a fixed hostname map. All internal services bind to `127.0.0.1`; there is no external DNS rebinding, cloud metadata access, or arbitrary private-network scanning.
