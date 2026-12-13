# Local-owner enrollment v1

Approved boundary: one OS account, one installation, one exact memory store. StarFur protects against shared API, other local accounts, and sessions without explicit opt-in. It makes no claim against administrator/root access, malicious code already running as the enrolled account, or an attacker controlling that account's UI. A separate principal, authenticated broker and protected files would be a different design.

## Who can act

- **Enroll or revoke:** the current platform-verified OS owner in a dedicated local terminal flow, with fresh confirmation bound to the exact action, installation, store and session. Startup, assistant prose, model proposals, environment/config flags, and restored files cannot enroll or restore authority. A local terminal flag proves neither the OS principal nor enrollment. Shared API callers, apartment bearers, persona, roleplay and adventure cannot enter this flow.
- **Use:** the same owner must explicitly opt in anew for a fresh ordinary local session. The session proof is not a bearer token and stays inside Core. A policy/route/binding check must still succeed for the requested persona, timeline and cutoffs. Ending a session, changing its selection, process restart or revocation does not carry its authority forward.
- **Persist:** a future writer must consume the confirmation once and compare against the actual current enrollment revision. Store a revoked tombstone. No rollback can silently revive old grants; restored/replaced stores or enrollment records are denied until separately reviewed. Enrollment is not permission to open, migrate or repair a database.

## Future adapter requirements

- **Native Windows:** derive the requesting principal from the actual process token and user SID, under the verified installation and store owner. Do not trust a username or PATH. Pin the resolved object identity and validate path components/ACLs using the supported native adapter. Do not treat WSL identity as equivalent to the Windows principal.
- **WSL:** check kernel credentials (including real/effective UID consistency) under the verified distro/account namespace at the confined local ingress. A numerical UID from another distribution or a client field is insufficient. Keep test identity scoped to the distro's own filesystem; deny Windows-mounted, linked, relocated or substituted stores until there is explicit evidence for a supported path.
- Both adapters must distinguish replacement from continuity using trusted installation identity and pinned store identity. Path equality or a digest supplied by the client is not proof. Store data and proofs remain local and are not included in diagnostic payloads. Unimplemented/unsupported checks deny.

M05 provides the pure transition and session-binding contract with synthetic attestations. It performs no OS, terminal, filesystem, database or model calls. M06 must establish ordering of revocation and disclosure; M07 must supply read-only disposable platform readiness; installed activation remains separately gated.
