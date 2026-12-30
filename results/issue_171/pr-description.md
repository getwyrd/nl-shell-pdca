## Summary
**User impact:** nl-shell's security notes did not say how it protects you when it talks to a model server. A later change could weaken one of those protections, and a reviewer would have no written rule to hold it against.

This PR updates the threat model to describe what the code does today: what a server can send, what it receives, which protections must hold, and where they stop. It changes documentation only; nl-shell behaves as before.

Reported in [#171](https://github.com/getwyrd/nl-shell/issues/171).

## What to look at
One file, `.oss-scanner/threat_model.md`, in two places:

- **Where untrusted input enters:** the local model socket and the development teacher server.
- **What must hold:** five entries on text shown in your terminal, response size, waiting time, where requests may go, and leaving the default socket. The socket entry further down now says which part is only planned.

The thing to judge is whether each sentence is true, and whether a reviewer could use it to catch a regression. Pay particular attention to the stated limits. They are written next to the protection they limit, not under "Known gaps", because that section tells reviewers not to report what it lists.

## Root cause
The network client (#151) and the choice of its endpoint (#152) were added without the threat model being brought up to date, apart from the later Ctrl-C entry (#170). The development teacher entry mentioned only unencrypted traffic, and the socket wording read as if protections that are still planned were already in place.

## Fix
- Items 8 and 11 now cover server-controlled input, how each caller handles it, the `http://` and `https://` cases, and what is sent. The state block holds at most the last exit status.
- New "What must hold" entries cover escaping and cutting server text, body size limits, the request deadline, no redirects, proxies or TLS downgrade, and `--dev-teacher` as the only way off the default socket.
- Limits are named where they apply:
  - a name lookup that never returns leaves its thread behind (#174);
  - a truncated response can be accepted (#175);
  - a negative chunk size lets one read go past the byte limit by up to a read buffer;
  - an over-limit `Content-Length` is shown uncut in the error.
- The entry on the model server's `0600` socket is marked as planned.

The last two limits are code behaviour that this PR documents and does not change.

## Verification
Code paths below are in `src/nl_shell/`; they are unchanged by this PR.

| Claim | Checked in code | Existing test in `tests/` |
|---|---|---|
| Server text in an error is folded to one line, cut to 200 characters, then escaped | `teacher_client.py:135-153`, `:606-615` | `test_teacher_client.py:897`, `:934` |
| A 200 body over the limit is refused; other bodies are cut at 800 bytes | `teacher_client.py:611-647` | `test_teacher_client.py:352`, `:370`, `:381`, `:391` |
| Redirects are not followed | `teacher_client.py:607-610` | `test_teacher_client.py:296-310` |
| `https://` checks the certificate and host name | `teacher_client.py:442-451` | `test_teacher_client.py:483-507` (settings) |
| `http://` to a non-loopback host warns | `teacher_client.py:259-264` | `test_teacher_endpoint.py:461`, `:478`, `:514` |
| The deadline is enforced and a late answer refused | `teacher_client.py:540-550` | `test_teacher_client.py:419`, `:438`, `:632` |
| Without `--dev-teacher`, a configured URL is refused | `teacher_client.py:229-236` | `test_teacher_endpoint.py:319`, `:330` |
| The reader drops backend error text | `reader.py:249-252` | `test_reader.py:178-187` |

Some statements have no shipped test, among them the negative chunk size case, the uncut length, and that no proxy variable is read. Those were checked by reading the code and by running the client against local test servers on Python 3.14.4.

No test is added: the change is prose, and a test that searched it for words would not show that it is true. The full test suite passes (8463 passed, 2 skipped), as do the docs checks for immutability, links and the ADR index.

Fixes #171
