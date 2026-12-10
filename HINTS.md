# Progressive Hints

1. The submitted URL and the eventual network destination are not necessarily the same.
2. Inspect the partner service's response. Does the preview policy run again after a redirect?
3. The hostname mapping is simulated. Which internal name is introduced by the redirect?
4. The admin endpoint checks a request header.
5. Inspect how the fetch helper builds `X-Preview-Tag`.
6. What happens when percent-decoded CRLF is inserted into a raw HTTP header value?
